# Karachi Grocery Price Comparison

An agentic pipeline that prices a family-of-4 grocery list across three
Karachi grocery-delivery platforms and picks the cheapest legitimate match
for each item, per outlet.

This started as a manually-driven browsing exercise (navigating each site
by hand, item by item) and was rebuilt here into an actual reproducible
script — see [Origin & honesty about automation](#origin--honesty-about-automation)
below for exactly what changed between those two passes and why that
matters if you're going to trust the numbers.

## What it does

```
python compare.py            # full 63-item list
python compare.py --limit 10 # quick test run
```

Outputs `data/comparison_output.csv`: one row per grocery item, with the
cheapest matching product name + price found at each of the three outlets.

## Outlets and how each is reached

| Outlet | Method | Why |
|---|---|---|
| **Naheed.pk** | Direct call to their public Typesense search API | Their results page ships empty HTML; a client-side widget fills it in by calling a public, rate-limited search key that's shipped in plaintext to every visitor's browser (`window.typesenseConfig`). This script calls that same endpoint with that same key — identical to what the site's own JS does, just without a browser. |
| **Diamond Super Market** (dsmonline.pk) | Plain HTTP GET + HTML parse | Old-school server-rendered Magento storefront — the search results page is real, complete HTML on the first response. No JS needed. Requires an `/{area}/` URL prefix (branch-specific inventory/pricing); `clifton` is used throughout. |
| **Metro Online** | Playwright (headless Chromium) | The only one of the three with no capturable JSON API — its live-search results render via client-side JS with no discoverable REST/XHR call in the network log. Needs real JS execution. |

## Selection logic (`compare.py::cheapest`)

For each outlet's search results:
1. Take the top 15 (outlet's own relevance ranking, not sorted by price).
2. **Keyword filter**: reject candidates that don't share at least half the
   query's meaningful words (handles cases like a "Daal Sev" snack showing
   up for a "daal chana" search — same keyword, wrong product).
3. **Size filter**: if the query specifies a quantity (e.g. `10kg`,
   `200g`), prefer candidates whose own listed size is within 0.5x–2x of
   that target, when any exist.
4. Return the cheapest survivor.

## Origin & honesty about automation

The original version of this comparison (63 items × 3 outlets) was done by
hand: a human-in-the-loop agent browsing each site, reading results,
judging which product was a legitimate match, catching wrong units
(per-250g vs per-kg listings), noticing genuine out-of-season
unavailability vs a bad search query, and retrying alternate phrasing when
a search came back empty (e.g. Naheed needed `"chana daal"`, not
`"daal chana"`, to surface the right product).

**This script automates the mechanical parts of that — querying, parsing,
filtering — but does not fully replicate that manual judgment.** Concretely:

- It does not retry alternate phrasing on an empty result — if a query
  comes back empty, that outlet is recorded as unavailable for that item,
  even if a rephrase would have found something (as happened for Daal Mash
  and Cumin Seeds on Naheed during the manual pass).
- The keyword/size filter is a heuristic, not perfect judgment — it
  meaningfully improved match quality during testing (see commit history:
  an earlier version without it picked a chana-flavored snack for a
  "daal chana" query because it was technically the cheapest result
  containing "daal"), but it can still occasionally prefer a slightly
  wrong product over a human's read of "this is obviously the right one."
- Out-of-season items (fresh orange, in August) are reported as
  "not found," same as a genuinely broken search — the script has no way
  to distinguish those two cases the way a human skimming the page can.

**Practical takeaway:** treat this script's output as a strong, fast first
pass — good enough to see the shape of the answer (which outlet tends to
be cheapest, roughly what the total basket costs) — and spot-check
anything that will actually inform a real purchase decision.

### Concrete failure modes observed in the full 63-item run

Rather than a vague "results may vary" disclaimer, here's exactly what
went wrong when this was run end-to-end, so you know what to watch for:

- **Unit words the size-regex doesn't recognize**: `cooking oil 5l` matched
  a 1-Liter pouch on Naheed. The regex looks for `l` or `ltr` immediately
  after a number; Naheed's listing said `"1 Liter Pouch"` — spelled out,
  so it wasn't recognized as having a size at all, which let it slip past
  the size filter entirely (candidates with no *detected* size aren't
  rejected, since many legitimately-unsized items like `"cucumber"` need
  to still be searchable).
- **Count-based quantities aren't understood**: `eggs tray 30` matched a
  6-pack on Naheed. The size filter only parses weight/volume units
  (kg/g/ml/l) - it has no concept of "a tray of 30 eggs" as a target
  quantity.
- **Metro's result-parser can pick up promotional content**: `onion 1kg`
  returned a completely unrelated "2KG Nuggets + 1KG Burger Patty
  Promotional Pack" on Metro. Metro's scraper reads name/price line-pairs
  from the whole page body (see `outlets_metro.py::_parse_results`) rather
  than from a scoped results container, since no such container was
  reliably identifiable - when a live search returns few genuine matches,
  it can pick up banner/promo content that also happens to contain a price.

None of these are silent — they're visible in the output CSV as a
plausible-looking but wrong row, which is exactly why this README says to
spot-check rather than trust blindly.

## Reusing this for a different list / city

`grocery_list.py` holds the 63-item list as a plain Python list of
`(search_query, category)` tuples — swap in your own list (any category
labels work) and rerun `compare.py`. The outlet integrations themselves
are Karachi-specific (these three platforms), but the pattern — a
requests-based scraper for server-rendered sites, a Playwright scraper for
JS-only sites, one shared keyword/size selection heuristic — is the
reusable part if you're pointing this at different delivery platforms
entirely.

## Setup

```bash
pip install -r requirements.txt
playwright install chromium
python compare.py
```

## Known quirks worth knowing before extending this

- Metro's search box is a live-search widget — no `Enter` keypress needed,
  just type and wait ~1.2s for results to render client-side.
- Metro occasionally shows a push-notification-permission overlay
  ("Dengage") mid-session that intercepts normal Playwright clicks even
  though the underlying element is visible/interactable — handled here
  with `force=True` on the click rather than trying to dismiss the overlay
  itself.
- Diamond's pricing/catalog is branch-specific; this project standardizes
  on the `clifton` branch throughout for consistency.

## Explicitly out of scope

This project prices and compares. It does not place orders, does not
handle payment, and does not create accounts on any of these platforms —
by design, not as a missing feature. See the project's original scoping
discussion: purchase actions always need a human's real-time confirmation,
which is a one-click decision this data is meant to inform, not replace.
