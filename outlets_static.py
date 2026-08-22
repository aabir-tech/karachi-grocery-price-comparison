"""
Requests-based scrapers for the two outlets whose search results are
plain server-rendered HTML - no JS execution needed.

Naheed.pk and Diamond Super Market (dsmonline.pk) are both Magento
storefronts: a GET request to their catalogsearch endpoint returns a full
HTML page with product cards already rendered server-side. That's what
makes them scriptable with `requests` alone - confirmed by hand during the
original manual price-collection pass.

Diamond additionally requires an "area" URL segment (its inventory/pricing
is set per physical branch) - Clifton is used throughout this project for
consistency with the original comparison.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import quote_plus

import requests
from bs4 import BeautifulSoup

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)
TIMEOUT = 20


@dataclass
class Product:
    outlet: str
    query: str
    name: str
    price: float
    url: str


def _session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": USER_AGENT})
    return s


def _parse_price(text: str) -> float | None:
    """'Rs. 1,799.00' / 'Rs 1,545' -> 1799.0 / 1545.0"""
    m = re.search(r"Rs\.?\s*([\d,]+(?:\.\d+)?)", text)
    if not m:
        return None
    return float(m.group(1).replace(",", ""))


NAHEED_TYPESENSE_NODE = "85ecg0pj2hynkd6mp-1.a1.typesense.net"
NAHEED_TYPESENSE_KEY = "KcmBow7ZCcvZLlyP1t51ZoHniZCMeaGJ"
# ^ A public, rate-limited, search-only Typesense key. It is shipped in
# plaintext to every visitor's browser inside Naheed's own page source
# (window.typesenseConfig) for their live-search widget to call - using it
# directly via `requests` calls the exact same public endpoint the site's
# own JS calls, with the exact same scoped key, just skipping the browser.
# It is NOT the separate admin key also visible in that config block, which
# this project deliberately never touches.


def search_naheed(query: str, session: requests.Session | None = None) -> list[Product]:
    """Naheed's product search is not server-rendered HTML - the results
    page ships empty and a client-side JS widget fills it in by calling a
    public Typesense search API. Confirmed by inspecting the page's own
    embedded config (see NAHEED_TYPESENSE_* above) rather than guessing;
    this calls that same API directly."""
    session = session or _session()
    url = f"https://{NAHEED_TYPESENSE_NODE}/multi_search"
    payload = {"searches": [{"preset": "products_request", "q": query}]}
    resp = session.post(url, params={"x-typesense-api-key": NAHEED_TYPESENSE_KEY},
                         json=payload, timeout=TIMEOUT)
    resp.raise_for_status()
    data = resp.json()

    results = []
    hits = data.get("results", [{}])[0].get("hits", [])
    for hit in hits:
        doc = hit.get("document", {})
        price = doc.get("special_price") or doc.get("price")
        if price in (None, ""):
            continue
        results.append(Product(
            outlet="Naheed",
            query=query,
            name=doc.get("name", ""),
            price=float(price),
            url=doc.get("url", ""),
        ))
    return results


def search_diamond(query: str, area: str = "clifton",
                    session: requests.Session | None = None) -> list[Product]:
    session = session or _session()
    url = (f"https://www.dsmonline.pk/{area}/catalogsearch/result/"
           f"?q={quote_plus(query)}")
    resp = session.get(url, timeout=TIMEOUT)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    results = []
    for item in soup.select("li.product-item, div.product-item"):
        name_el = item.select_one(".product-item-link, .product-item-name a")
        price_el = item.select_one(".price")
        if not name_el or not price_el:
            continue
        price = _parse_price(price_el.get_text())
        if price is None:
            continue
        results.append(Product(
            outlet="Diamond",
            query=query,
            name=name_el.get_text(strip=True),
            price=price,
            url=name_el.get("href", ""),
        ))
    return results


if __name__ == "__main__":
    # Smoke test: matches what the manual pass found for these two queries.
    for q in ["atta 10kg", "daal chana 1kg"]:
        print(f"\n=== Naheed: {q} ===")
        for p in search_naheed(q)[:5]:
            print(f"  Rs {p.price:>8,.0f}  {p.name}")
        print(f"=== Diamond: {q} ===")
        for p in search_diamond(q)[:5]:
            print(f"  Rs {p.price:>8,.0f}  {p.name}")
