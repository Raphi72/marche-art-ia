#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Art Market Scraper (public pages only)
- Christie's: list of sales from /en/results
- Phillips: list page from /calendar/results (public) + follow links when available
- Artfacts: often JS-heavy -> optional Playwright extractor stub
- Sotheby's: results page requires login -> do not scrape behind login

Exports: CSV + JSON
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Iterable, Optional, List, Dict, Any
from urllib.parse import urljoin, urlparse

import httpx
import pandas as pd
from bs4 import BeautifulSoup


USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0 Safari/537.36"
)

DEFAULT_HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
}

@dataclass
class Sale:
    source: str
    sale_title: str
    sale_url: str
    location: Optional[str] = None
    sale_type: Optional[str] = None  # live / online / etc
    date_text: Optional[str] = None  # raw text as displayed
    scraped_at: str = datetime.utcnow().isoformat()


class Fetcher:
    def __init__(self, timeout: float = 30.0, sleep_s: float = 0.8):
        self.client = httpx.Client(timeout=timeout, headers=DEFAULT_HEADERS, follow_redirects=True)
        self.sleep_s = sleep_s

    def get_html(self, url: str) -> str:
        r = self.client.get(url)
        r.raise_for_status()
        time.sleep(self.sleep_s)
        return r.text

    def close(self) -> None:
        self.client.close()


def clean_text(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


# ---------------------------
# Christie's (public)
# ---------------------------

def scrape_christies_sales(fetcher: Fetcher, max_sales: int = 50) -> List[Sale]:
    """
    Scrape the public Christie's results calendar.
    Page shows sale blocks with title links and sometimes "View Results".
    """
    url = "https://www.christies.com/en/results"
    html = fetcher.get_html(url)
    soup = BeautifulSoup(html, "lxml")

    sales: List[Sale] = []

    # On the public page, each sale title is an <a> in a heading area.
    # We'll collect links that look like a sale page.
    for a in soup.select("a[href]"):
        href = a.get("href", "")
        text = clean_text(a.get_text(" "))
        if not text:
            continue

        # Heuristic: sale pages often are under /en/auction/ or "onlineonly.christies.com" etc.
        full = urljoin(url, href)

        if "christies.com/en/" in full or "onlineonly.christies.com" in full:
            # Avoid nav links like education/help
            if any(bad in full for bad in ["/help", "/education", "/careers", "/press"]):
                continue
            # Very light filtering: keep titles that look like sale titles
            if len(text) < 4:
                continue

            sales.append(
                Sale(
                    source="christies",
                    sale_title=text,
                    sale_url=full,
                )
            )

        if len(sales) >= max_sales:
            break

    # De-duplicate by URL
    uniq: Dict[str, Sale] = {}
    for s in sales:
        uniq[s.sale_url] = s
    return list(uniq.values())


# ---------------------------
# Phillips (public)
# ---------------------------

def scrape_phillips_results_index(fetcher: Fetcher) -> List[Sale]:
    """
    The /calendar/results page is a public index UI; links to departments and filters.
    We extract any internal links that look like "past auctions" or "results" content,
    then you can follow those pages similarly.
    """
    base = "https://www.phillips.com/calendar/results"
    html = fetcher.get_html(base)
    soup = BeautifulSoup(html, "lxml")

    sales: List[Sale] = []

    for a in soup.select("a[href]"):
        href = a.get("href", "")
        text = clean_text(a.get_text(" "))
        full = urljoin(base, href)

        # Keep likely result pages / auctions pages
        if "phillips.com" not in urlparse(full).netloc:
            continue
        if any(k in full for k in ["/auctions/past", "/calendar/", "/article/"]):
            if text:
                sales.append(Sale(source="phillips", sale_title=text, sale_url=full))

    # De-duplicate
    uniq = {s.sale_url: s for s in sales}
    return list(uniq.values())


# ---------------------------
# Artfacts (often JS-heavy)
# ---------------------------

def scrape_artfacts_with_playwright(url: str = "https://artfacts.net/lists/global_top_100_artists",
                                   max_rows: int = 120) -> List[Dict[str, Any]]:
    """
    Optional: Artfacts pages can be rendered client-side.
    This function uses Playwright to render and then parse DOM text.
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        raise RuntimeError("Playwright not installed. Run: pip install playwright && playwright install chromium") from e

    rows: List[Dict[str, Any]] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(user_agent=USER_AGENT)
        page.goto(url, wait_until="networkidle", timeout=60000)

        # You will likely need to adjust selectors based on the actual DOM.
        # We'll grab all links that look like artist pages and their nearby rank number.
        link_elems = page.query_selector_all('a[href*="/artist/"]')

        for elem in link_elems[:max_rows]:
            name = (elem.inner_text() or "").strip()
            href = elem.get_attribute("href") or ""
            full = urljoin(url, href)
            if not name:
                continue
            rows.append({"artist": name, "artist_url": full, "source": "artfacts"})

        browser.close()

    # De-duplicate
    uniq = {(r["artist_url"]): r for r in rows}
    return list(uniq.values())


# ---------------------------
# Utilities: export
# ---------------------------

def export_sales(sales: Iterable[Sale], out_prefix: str = "art_market_sales") -> None:
    data = [asdict(s) for s in sales]
    df = pd.DataFrame(data)

    df.to_csv(f"{out_prefix}.csv", index=False, encoding="utf-8-sig")
    with open(f"{out_prefix}.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"[OK] Saved: {out_prefix}.csv and {out_prefix}.json ({len(df)} rows)")


def main() -> None:
    fetcher = Fetcher()
    all_sales: List[Sale] = []

    # Christie's (public results page)
    try:
        christies = scrape_christies_sales(fetcher, max_sales=80)
        print(f"Christie's: {len(christies)} links")
        all_sales.extend(christies)
    except Exception as e:
        print(f"[WARN] Christie's scrape failed: {e}")

    # Phillips (public index page)
    try:
        phillips = scrape_phillips_results_index(fetcher)
        print(f"Phillips index: {len(phillips)} links")
        all_sales.extend(phillips)
    except Exception as e:
        print(f"[WARN] Phillips scrape failed: {e}")

    fetcher.close()

    export_sales(all_sales, out_prefix="art_market_sales_public")

    # Optional Artfacts (JS)
    # Uncomment if you installed Playwright and want artist list signals
    # try:
    #     artists = scrape_artfacts_with_playwright()
    #     with open("artfacts_top_artists.json", "w", encoding="utf-8") as f:
    #         json.dump(artists, f, ensure_ascii=False, indent=2)
    #     print(f"Artfacts artists: {len(artists)}")
    # except Exception as e:
    #     print(f"[WARN] Artfacts Playwright scrape failed: {e}")


if __name__ == "__main__":
    main()
