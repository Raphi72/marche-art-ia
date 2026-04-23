#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Art Market Scraper V3 (Stealth & Robust)
----------------------------------------
- Includes Anti-Detection measures
- Robust Price Extraction
- Automatic Retries
"""

import os
import json
import time
import csv
import random
import re
from datetime import datetime, timezone
from dataclasses import dataclass, asdict
from typing import List, Optional

# Try importing Playwright
try:
    from playwright.sync_api import sync_playwright, Page, TimeoutError as PlaywrightTimeout
except ImportError:
    print("ERREUR: Playwright n'est pas installé.")
    print("Veuillez exécuter : pip install playwright && playwright install chromium")
    exit(1)


# --- Configuration ---
HEADLESS = False  # Set to False allows you to solve CAPTCHAs manually if needed
TIMEOUT_MS = 60000
MAX_SALES_TO_SCRAPE = None
MAX_LOTS_PER_SALE = None 

@dataclass
class ArtLot:
    source: str
    sale_title: str
    sale_date: str
    lot_number: str
    artist: str
    title: str
    price_estimate: str
    price_realized: str
    url: str
    image_url: str
    local_image_path: Optional[str] = None
    scraped_at: str = datetime.now(timezone.utc).isoformat()

class ArtScraper:
    def __init__(self):
        self.results: List[ArtLot] = []
        self.download_folder = "images"
        if not os.path.exists(self.download_folder):
            os.makedirs(self.download_folder)

    def clean_text(self, text: Optional[str]) -> str:
        if not text:
            return ""
        return " ".join(text.strip().split())
    
    def random_sleep(self, min_sec=2, max_sec=5):
        time.sleep(random.uniform(min_sec, max_sec))

    def download_image(self, page: Page, url: str, lot_id: str, source: str) -> Optional[str]:
        if not url or url.startswith("data:"):
            return None
        try:
            # Filter out tiny placeholders or tracking pixels if possible
            if "spacer" in url or "transparent" in url:
                return None

            ext = "jpg"
            if ".png" in url.lower(): ext = "png"
            if ".webp" in url.lower(): ext = "webp"
            
            safe_id = "".join(c for c in lot_id if c.isalnum() or c in ('-','_'))[:20]
            filename = f"{source}_{safe_id}_{int(time.time())}.{ext}"
            filepath = os.path.join(self.download_folder, filename)
            
            # Use Playwright's request context to share cookies/headers
            response = page.context.request.get(url)
            if response.status == 200:
                with open(filepath, "wb") as f:
                    f.write(response.body())
                return filepath
            return None
        except Exception as e:
            # print(f"Image download error: {e}") 
            return None

    def safe_goto(self, page: Page, url: str, retries=3):
        for i in range(retries):
            try:
                page.goto(url, timeout=TIMEOUT_MS, wait_until="domcontentloaded")
                return True
            except Exception as e:
                print(f"   [Retry {i+1}/{retries}] Navigation failed: {e}")
                time.sleep(5)
        return False

    def scrape_christies(self, page: Page):
        print("\n--- Starting Christie's Scraping ---")
        base_url = "https://www.christies.com/en/results"
        
        if not self.safe_goto(page, base_url):
            print("[ERROR] Could not load Christie's main page.")
            return

        # Cookie consent handling
        try:
            page.wait_for_selector("#onetrust-accept-btn-handler", timeout=5000)
            page.click("#onetrust-accept-btn-handler")
            print("   [Log] Clicked Cookie Banner")
        except:
            pass

        self.random_sleep(2, 4)
        
        # Scroll
        for _ in range(5):
            page.mouse.wheel(0, 5000)
            time.sleep(1)

        # Extract Sales
        sale_links = page.evaluate("""() => {
            return Array.from(document.querySelectorAll('a'))
                .map(a => ({href: a.href, text: a.innerText}))
                .filter(l => l.href.includes('/auction/') || l.href.includes('onlineonly.christies.com'));
        }""")

        unique_sales = {}
        for s in sale_links:
            if s['href'] not in unique_sales and len(s['text']) > 5:
                unique_sales[s['href']] = self.clean_text(s['text'])

        print(f"Found {len(unique_sales)} potential sales.")
        
        processed = 0
        for url, title in unique_sales.items():
            if MAX_SALES_TO_SCRAPE and processed >= MAX_SALES_TO_SCRAPE: break
            print(f" -> Accessing: {title}")
            self.scrape_christies_sale(page, url, title)
            processed += 1

    def scrape_christies_sale(self, page: Page, url: str, title: str):
        # Fix URL for browsing lots
        target_url = url
        if "overview" in url:
            target_url = url.replace("overview", "browse-lots")
        elif "onlineonly" not in url and not url.endswith("/browse-lots"):
             target_url = url.rstrip("/") + "/browse-lots"

        if not self.safe_goto(page, target_url):
            return

        # Wait for lots
        try:
            page.wait_for_selector(".chr-lot-tile", timeout=15000)
        except:
            print("   [Log] No lots found immediately.")
            return

        # Scroll
        for _ in range(5):
            page.evaluate("window.scrollBy(0, document.body.scrollHeight)")
            time.sleep(1.5)

        # Scrape Data using JS
        lots = page.evaluate("""() => {
            return Array.from(document.querySelectorAll('.chr-lot-tile')).map(node => {
                const txt = node.innerText;
                
                // Try to find the best image source
                const imgNode = node.querySelector('img');
                let img = "";
                if (imgNode) {
                    // Check srcset for highest res, or data-src
                    if (imgNode.srcset) {
                        // naive parse: take last url in srcset
                        const parts = imgNode.srcset.split(",");
                        const lastPart = parts[parts.length - 1].trim().split(" ")[0];
                        img = lastPart;
                    } 
                    else if (imgNode.dataset.src) img = imgNode.dataset.src;
                    else img = imgNode.src;
                }
                
                const link = node.querySelector('a')?.href;
                
                // Specifics
                const artist = node.querySelector('.chr-lot-tile__artist')?.innerText || 
                               node.querySelector('.chr-lot-tile__primary-title')?.innerText || "";
                const title = node.querySelector('.chr-lot-tile__title')?.innerText || 
                              node.querySelector('.chr-lot-tile__secondary-title')?.innerText || "";
                
                return {
                    full_text: txt,
                    artist: artist,
                    title: title,
                    image_url: img,
                    url: link
                };
            });
        }""")

        print(f"   Found {len(lots)} lots.")

        for i, data in enumerate(lots):
            if MAX_LOTS_PER_SALE and i >= MAX_LOTS_PER_SALE: break
            
            # Robust extraction from full text if specific parsing failed
            price_realised = ""
            price_est = ""
            
            # Regex to find prices like USD 4,000 or GBP 500
            prices = re.findall(r'(?:USD|EUR|GBP|HKD|CHF|£|\$|€)[\s]*[\d,.]+', data['full_text'].upper())
            if prices:
                if len(prices) >= 2:
                    price_est = prices[0]
                    price_realised = prices[-1] # Usually the last one is the realised price
                else:
                    price_est = prices[0]

            local_img = self.download_image(page, data['image_url'], f"{i}", "christies")

            self.results.append(ArtLot(
                source="christies",
                sale_title=title,
                sale_date=datetime.now().strftime("%Y-%m-%d"),
                lot_number=str(i+1),
                artist=self.clean_text(data['artist']),
                title=self.clean_text(data['title']),
                price_estimate=price_est,
                price_realized=price_realised,
                url=data['url'],
                image_url=data['image_url'],
                local_image_path=local_img
            ))


    def scrape_sothebys(self, page: Page):
        print("\n--- Starting Sotheby's Scraping ---")
        
        # 1. Homepage checks to build trust / cookies
        try:
            print("   [Log] Visiting Sotheby's Homepage first (Anti-Bot)...")
            self.safe_goto(page, "https://www.sothebys.com/en/")
            self.random_sleep(5, 8) # Wait a bit longer for DataDome checks to pass
            # Cookie Consent
            try:
                page.wait_for_selector("#onetrust-accept-btn-handler", timeout=5000)
                page.click("#onetrust-accept-btn-handler")
                print("   [Log] Clicked Cookie Banner")
            except:
                pass
        except:
            pass

        base_url = "https://www.sothebys.com/en/results"
        print(f"   [Log] Navigating to {base_url}...")
        
        if not self.safe_goto(page, base_url):
            print("[ERROR] Could not load Sotheby's results page.")
            return

        try:
            page.wait_for_load_state("networkidle", timeout=10000)
        except:
            pass
            
        # Scroll to load potential dynamic content
        for _ in range(4):
            page.mouse.wheel(0, 2000)
            time.sleep(1.5)

        time.sleep(2) # Hard wait for JS rendering

        # Extract Sale Links (Sotheby's usually has /buy/auction or /auctions/ on their calendar/results)
        sale_links = page.evaluate("""() => {
             const links = Array.from(document.querySelectorAll('a'));
             return links
                .filter(a => (a.href.includes('/auctions/20') || a.href.includes('/buy/auction/')) && !a.href.includes('/lot/'))
                .map(a => {
                    // Sometimes the text is inside a span/div within the link
                    let text = a.innerText.trim();
                    if (!text) {
                        const nextSibling = a.nextElementSibling;
                        if (nextSibling) text = nextSibling.innerText.trim();
                    }
                    return {href: a.href, text: text || "Sotheby's Sale"};
                });
        }""")

        unique_sales = {}
        for s in sale_links:
            clean_title = self.clean_text(s['text'])
            if s['href'] not in unique_sales:
                unique_sales[s['href']] = clean_title

        print(f"Found {len(unique_sales)} Sotheby's sales.")

        processed = 0
        for url, title in unique_sales.items():
            if MAX_SALES_TO_SCRAPE and processed >= MAX_SALES_TO_SCRAPE: break
            print(f" -> Accessing: {title}")
            self.scrape_sothebys_sale(page, url, title)
            processed += 1

    def scrape_sothebys_sale(self, page: Page, url: str, title: str):
        if not self.safe_goto(page, url): return

        # Scroll to load lots
        print("   [Log] Scrolling to load Sotheby's lots...")
        time.sleep(3) # Wait for page structure to appear before scrolling

        for _ in range(6):
            page.mouse.wheel(0, 5000)
            time.sleep(1.5)
            
        time.sleep(4) # Additional wait for images and prices to render fully

        lots = page.evaluate("""() => {
            const allLinks = Array.from(document.querySelectorAll("a"));
            // Sotheby's lot pages usually contain '/lot/' or are just numerical links inside an auction
            const potentialLots = allLinks.filter(a => 
                (a.href.includes('/lot/') || (a.href.includes('/buy/auction/') && a.innerText.match(/\\d+/))) && a.innerText.length > 3
            );
            
            const uniqueNodes = [];
            const seen = new Set();
            potentialLots.forEach(n => {
                if(!seen.has(n.href)){
                    seen.add(n.href);
                    uniqueNodes.push(n);
                }
            });

            return uniqueNodes.map(node => {
                // Find nearest container for text/image
                let container = node.closest('li') || node.closest('div[class*="lot"]') || node.closest('div') || node;
                
                // Get image
                const imgNode = container.querySelector('img') || node.querySelector('img');
                const img = imgNode?.src || imgNode?.dataset?.src || "";
                
                const txt = container.innerText;
                
                // Heuristics for Artist/Title
                const parts = txt.split('\\n').filter(s => s.trim().length > 0);
                let artist = "Unknown";
                let lotTitle = "Untitled";
                if (parts.length > 0) artist = parts[0];
                if (parts.length > 1) lotTitle = parts[1];

                return {
                    full_text: txt,
                    artist: artist,
                    title: lotTitle,
                    image_url: img,
                    url: node.href
                };
            });
        }""")

        print(f"   Found {len(lots)} lots.")
        
        if len(lots) == 0:
            print("   [Warn] Found 0 lots. Taking debug screenshot...")
            page.screenshot(path="debug_sothebys.png")

        for i, data in enumerate(lots):
            if MAX_LOTS_PER_SALE and i >= MAX_LOTS_PER_SALE: break

            price_realised = ""
            prices = re.findall(r'(?:USD|GBP|HKD|CHF|EUR|£|\$|€)[\s]*[\d,.]+', data['full_text'].upper())
            if prices:
                price_realised = prices[-1]

            local_img = self.download_image(page, data['image_url'], f"soth_{i}", "sothebys")

            self.results.append(ArtLot(
                source="sothebys",
                sale_title=title,
                sale_date=datetime.now().strftime("%Y-%m-%d"),
                lot_number=str(i+1),
                artist=self.clean_text(data['artist']),
                title=self.clean_text(data['title']),
                price_estimate="", 
                price_realized=price_realised,
                url=data['url'],
                image_url=data['image_url'],
                local_image_path=local_img
            ))

    def scrape_artfact(self, page: Page):
        """
        Scrapes Invaluable.com (formerly Artfact) - Search Results
        """
        print("\n--- Starting Artfact (Invaluable) Scraping ---")
        base_url = "https://www.invaluable.com/search?keyword=fine+art"
        
        # Navigate and wait for stability
        if not self.safe_goto(page, base_url):
            print("[ERROR] Could not load Artfact.")
            return

        try:
            page.wait_for_load_state("networkidle", timeout=10000)
        except:
            pass

        # Cookie Banner
        try:
            page.wait_for_selector("#onetrust-accept-btn-handler", timeout=5000)
            page.click("#onetrust-accept-btn-handler")
            print("   [Log] Clicked Cookie Banner")
            time.sleep(2) # Wait for potential reload after cookie
        except:
            pass
            
        print("   [Log] Browsing Fine Art...")
        
        # Scroll using mouse to start loading dynamic content
        print("   [Log] Scrolling to load items...")
        try:
            for _ in range(5):
                page.mouse.wheel(0, 1000)
                time.sleep(1.0)
        except Exception as e:
            print(f"   [Warn] Scrolling issue: {e}")

        # Hard wait to ensure rendering is done (safer than waiting for specific selector)
        time.sleep(5)

        # Extract - BROAD STRATEGY
        try:
            lots = page.evaluate("""() => {
                // Grab ALL links on the page
                const allLinks = Array.from(document.querySelectorAll("a"));
                
                // Filter for anything that looks like an auction lot
                const potentialLots = allLinks.filter(a => 
                    (a.href.includes('/auction-lot/') || a.href.includes('/lot/')) &&
                    !a.href.includes('login') &&
                    a.innerText.length > 5 // Avoid empty links
                );
                
                // Deduplicate
                const uniqueNodes = [];
                const seen = new Set();
                potentialLots.forEach(n => {
                    if(!seen.has(n.href)){
                        seen.add(n.href);
                        uniqueNodes.push(n);
                    }
                });

                return uniqueNodes.slice(0, 50).map(node => {
                    // Try to find an image nearby
                    let container = node.closest('div') || node;
                    const img = container.querySelector('img')?.src || node.querySelector('img')?.src || "";
                    const txt = container.innerText;
                    
                    const parts = txt.split('\\n').filter(s => s.trim().length > 0);
                    let artist = "Unknown";
                    let title = "Untitled";
                    if (parts.length > 0) artist = parts[0];
                    if (parts.length > 1) title = parts[1];

                    return {
                        full_text: txt,
                        artist: artist,
                        title: title,
                        image_url: img,
                        url: node.href
                    };
                });
            }""")

            print(f"   Found {len(lots)} lots on Artfact.")
            
            if len(lots) == 0:
                print("   [Warn] Found 0 lots. Taking debug screenshot...")
                page.screenshot(path="debug_artfact.png")
                print("   [Log] Saved 'debug_artfact.png'")

            for i, data in enumerate(lots):
                if MAX_LOTS_PER_SALE and i >= MAX_LOTS_PER_SALE: break
                
                price_realised = ""
                prices = re.findall(r'(?:USD|EUR|GBP|€|\$|£|AUD|CAD)[\s]*[\d,.]+', data['full_text'].upper())
                if prices:
                    price_realised = prices[-1]

                local_img = self.download_image(page, data['image_url'], f"artf_{i}", "artfact")

                self.results.append(ArtLot(
                    source="artfact",
                    sale_title="Invaluable Search",
                    sale_date=datetime.now().strftime("%Y-%m-%d"),
                    lot_number=str(i+1),
                    artist=self.clean_text(data['artist']),
                    title=self.clean_text(data['title']),
                    price_estimate="", 
                    price_realized=price_realised,
                    url=data['url'],
                    image_url=data['image_url'],
                    local_image_path=local_img
                ))
        except Exception as e:
            print(f"   [Error] Extraction failed: {e}")
            page.screenshot(path="debug_artfact_error.png")
            
    def export_data(self, filename="art_market_data_v2"):
        if not self.results:
            print("No data.")
            return
        
        # Save JSON
        with open(f"{filename}.json", "w", encoding="utf-8") as f:
            json.dump([asdict(x) for x in self.results], f, ensure_ascii=False, indent=2)
        print(f"[SUCCESS] Saved {len(self.results)} items.")

def main():
    print("=== Art Market Scraper ===")
    print("1. Christie's")
    print("2. Artfact (Invaluable)")
    print("3. Sotheby's")
    print("4. Tout (All)")
    choice = input("Quel site voulez-vous scrapper ? (1/2/3/4) : ").strip()

    print("\nLaunching Stealth Browser...")
    scraper = ArtScraper()

    with sync_playwright() as p:
        # STEALTH ARGS to avoid detection
        browser = p.chromium.launch(
            headless=HEADLESS,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-infobars"
            ]
        )
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 720},
            locale="fr-FR"
        )
        
        # Inject evasion scripts
        page = context.new_page()
        page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
        """)

        try:
            if choice in ["1", "4"]:
                scraper.scrape_christies(page)
            
            if choice in ["2", "4"]:
                scraper.scrape_artfact(page)

            if choice in ["3", "4"]:
                scraper.scrape_sothebys(page)
                
        except Exception as e:
            print(f"Global Error: {e}")
        finally:
            browser.close()

    scraper.export_data()

if __name__ == "__main__":
    main()
