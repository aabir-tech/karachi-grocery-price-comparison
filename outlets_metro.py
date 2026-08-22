"""
Playwright-based scraper for Metro Online.

Unlike Naheed and Diamond (see outlets_static.py), Metro's search results
are not exposed through any capturable JSON API - inspecting the network
log during a live search only shows static asset requests, not a REST/XHR
call. Its search box is a live-search widget: typing into it triggers a
client-side re-render with no page navigation and no `Return` keypress
needed. Reproducing that requires actual JS execution, hence Playwright.

This mirrors the exact interaction discovered by hand during the manual
price-collection pass: click the search box, type the query, wait briefly
for the live results to render, then read the product cards.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass

from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

SEARCH_BOX_SELECTOR = 'input[placeholder="Search products..."]'
WAIT_AFTER_TYPE_MS = 1200


@dataclass
class Product:
    outlet: str
    query: str
    name: str
    price: float


def _parse_price(text: str) -> float | None:
    m = re.search(r"Rs\.?\s*([\d,]+(?:\.\d+)?)", text)
    if not m:
        return None
    return float(m.group(1).replace(",", ""))


def search_metro_batch(queries: list[str], headless: bool = True) -> dict[str, list[Product]]:
    """Runs one browser session for the whole batch (not one per query) -
    Metro's search box keeps working across repeated searches in the same
    page, so there is no need to reload between items."""
    results: dict[str, list[Product]] = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        page = browser.new_page(user_agent=(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"))
        page.goto("https://metro-online.pk", timeout=30000)

        # Dismiss the location/notification popup if present - same as the
        # manual pass had to.
        try:
            page.get_by_role("button", name="×").click(timeout=4000)
        except PWTimeout:
            pass

        try:
            page.wait_for_selector(SEARCH_BOX_SELECTOR, timeout=10000)
        except PWTimeout:
            browser.close()
            raise RuntimeError(
                "Metro's search box never appeared - the site's markup may "
                "have changed since this scraper was written."
            )

        for query in queries:
            box = page.locator(SEARCH_BOX_SELECTOR)
            # force=True: a push-notification-permission overlay ("Dengage")
            # can appear mid-session and intercepts normal clicks even
            # though the search box itself is visible/enabled underneath
            # it. The overlay doesn't block typing/search, just the
            # actionability check, so bypassing that check is safe here.
            box.click(click_count=3, force=True)
            box.fill("")
            box.type(query)
            page.wait_for_timeout(WAIT_AFTER_TYPE_MS)

            cards_text = page.evaluate("document.body.innerText")
            results[query] = _parse_results(cards_text, query)

        browser.close()
    return results


def _parse_results(body_text: str, query: str) -> list[Product]:
    """Metro's live-search results render as repeating (name, price) line
    pairs at the top of the page body. This mirrors how the manual pass
    read them via get_page_text - name line immediately followed by a
    'Rs. N,NNN' line, optionally preceded by a discount-percent line."""
    lines = [l.strip() for l in body_text.splitlines() if l.strip()]
    products = []
    for i, line in enumerate(lines):
        m = re.match(r"^Rs\.?\s*[\d,]+", line)
        if m and i > 0:
            price = _parse_price(line)
            name = lines[i - 1]
            # skip banner/promo lines that aren't real product names
            if price and not name.lower().startswith(("deliver to", "%", "anniversary")):
                products.append(Product(outlet="Metro", query=query, name=name, price=price))
    return products


if __name__ == "__main__":
    out = search_metro_batch(["atta 10kg", "daal chana 1kg"])
    for q, prods in out.items():
        print(f"\n=== Metro: {q} ===")
        for p in prods[:5]:
            print(f"  Rs {p.price:>8,.0f}  {p.name}")
