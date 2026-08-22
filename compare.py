"""
Runs the full 63-item list against all three outlets and writes a
comparison CSV.

WHAT THIS AUTOMATES vs WHAT IT DOESN'T (read this before trusting the
output blindly - see README "Honesty about automation" section for the
full version):

  - Fully automated: querying each outlet, parsing results, picking the
    outlet's cheapest RETURNED result.
  - NOT automated: the manual judgment calls made in the original pass -
    rejecting a wrong product variant (e.g. skin lotion showing up for
    "cooking cream"), catching unit mismatches (per-250g vs per-kg),
    deciding a substitute is "close enough", noticing an item is
    genuinely out of season vs just badly searched. This script's
    "cheapest result" is a reasonable first pass, not a guarantee it
    picked the right product - spot-check anything surprising before
    using the numbers for a real purchase decision.

Usage:
    python compare.py                  # full 63-item list
    python compare.py --limit 10       # quick test run
    python compare.py --list mylist.py # use a different item list
"""
from __future__ import annotations

import argparse
import csv
import sys
import time
from pathlib import Path

from grocery_list import GROCERY_LIST
from outlets_static import search_naheed, search_diamond
from outlets_metro import search_metro_batch

OUT_CSV = Path(__file__).parent / "data" / "comparison_output.csv"


import re

TOP_N_FOR_PRICE_PICK = 15
UNIT_TOKENS = {"kg", "g", "gm", "gms", "ml", "l", "ltr", "litre", "liter",
                "pack", "pcs", "piece", "dozen", "tray", "box", "bunch"}
SPELLING_EQUIV = {"daal": "dal"}  # normalize common alt-spellings both ways


def _keywords(query: str) -> set[str]:
    """Strip numbers, units and stopwords, leaving the words that actually
    identify WHAT the item is (as opposed to how much of it)."""
    words = re.findall(r"[a-zA-Z]+", query.lower())
    kept = {w for w in words if w not in UNIT_TOKENS and len(w) > 2}
    return {SPELLING_EQUIV.get(w, w) for w in kept}


def _target_size(query: str) -> tuple[float, str] | None:
    """'atta 10kg' -> (10000, 'g') in grams/ml normalized units, or None if
    the query doesn't specify a size (e.g. 'banana dozen')."""
    m = re.search(r"(\d+(?:\.\d+)?)\s*(kg|g|gm|ml|l|ltr)\b", query.lower())
    if not m:
        return None
    qty, unit = float(m.group(1)), m.group(2)
    grams_or_ml = qty * 1000 if unit in ("kg", "l", "ltr") else qty
    return grams_or_ml, ("g" if unit in ("kg", "g", "gm") else "ml")


def _candidate_matches_keywords(name: str, keywords: set[str]) -> bool:
    if not keywords:
        return True
    name_words = {SPELLING_EQUIV.get(w, w) for w in re.findall(r"[a-zA-Z]+", name.lower())}
    # require at least half the query's content words (rounded up) to
    # actually appear in the product name - not literal 100%, since brand
    # prefixes/suffixes vary, but enough to reject same-keyword-different-
    # product cases like "daal sev" (a snack) matching a "daal chana" query.
    hits = len(keywords & name_words)
    return hits >= max(1, -(-len(keywords) // 2))  # ceil(len/2)


def cheapest(products, query: str) -> tuple[str, float] | tuple[None, None]:
    if not products:
        return None, None

    keywords = _keywords(query)
    target = _target_size(query)

    filtered = [p for p in products[:TOP_N_FOR_PRICE_PICK]
                if _candidate_matches_keywords(p.name, keywords)]
    if not filtered:
        filtered = products[:TOP_N_FOR_PRICE_PICK]  # keyword filter too strict - fall back

    if target:
        target_qty, target_unit = target
        sized = []
        for p in filtered:
            m = re.search(r"(\d+(?:\.\d+)?)\s*(kg|g|gm|ml|l|ltr)\b", p.name.lower())
            if not m:
                continue
            qty, unit = float(m.group(1)), m.group(2)
            grams_or_ml = qty * 1000 if unit in ("kg", "l", "ltr") else qty
            p_unit = "g" if unit in ("kg", "g", "gm") else "ml"
            if p_unit == target_unit and 0.5 <= grams_or_ml / target_qty <= 2.0:
                sized.append(p)
        if sized:
            filtered = sized  # prefer size-matched candidates when we found any

    best = min(filtered, key=lambda p: p.price)
    return best.name, best.price


def run(items: list[tuple[str, str]]):
    rows = []
    queries = [q for q, _cat in items]

    print(f"Querying Metro for all {len(queries)} items in one browser session...")
    metro_results = search_metro_batch(queries)

    for i, (query, category) in enumerate(items, start=1):
        print(f"[{i}/{len(items)}] {query} ({category})")

        try:
            naheed_products = search_naheed(query)
        except Exception as e:
            print(f"  Naheed FAILED: {e}")
            naheed_products = []
        time.sleep(0.3)  # light politeness delay between outlet calls

        try:
            diamond_products = search_diamond(query)
        except Exception as e:
            print(f"  Diamond FAILED: {e}")
            diamond_products = []
        time.sleep(0.3)

        metro_products = metro_results.get(query, [])

        n_name, n_price = cheapest(naheed_products, query)
        m_name, m_price = cheapest(metro_products, query)
        d_name, d_price = cheapest(diamond_products, query)

        rows.append({
            "item": query,
            "category": category,
            "naheed_product": n_name or "N/A",
            "naheed_price": n_price or "",
            "metro_product": m_name or "N/A",
            "metro_price": m_price or "",
            "diamond_product": d_name or "N/A",
            "diamond_price": d_price or "",
        })

    OUT_CSV.parent.mkdir(exist_ok=True)
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nDone. Wrote {len(rows)} rows -> {OUT_CSV}")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None,
                         help="only run the first N items (for a quick test)")
    args = parser.parse_args()

    items = GROCERY_LIST[: args.limit] if args.limit else GROCERY_LIST
    run(items)
