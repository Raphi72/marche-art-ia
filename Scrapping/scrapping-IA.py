import json
import re
import time
import hashlib
from pathlib import Path

from playwright.sync_api import sync_playwright
from google import genai
from google.genai import types


# =========================
# CONFIG
# =========================
GEMINI_API_KEY = "AIzaSyAgo6-Mc1X5xf7ulfENANLwW-j1r6z7aaA"
MODEL_NAME = "gemini-2.5-flash"  # "flash" = rapide/moins cher, "pro" = plus précis

WORKDIR = Path("ai_scrape_output")
ASSETS_DIR = WORKDIR / "assets"
OUT_JSONL = WORKDIR / "records.jsonl"

ASSETS_DIR.mkdir(parents=True, exist_ok=True)


def sha1(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


from playwright.sync_api import sync_playwright, TimeoutError as PwTimeoutError
from pathlib import Path
import hashlib
import time

def sha1(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()

def take_screenshot_and_html(url: str, out_dir: Path, timeout_ms: int = 90000, retries: int = 2):
    key = sha1(url)
    png_path = out_dir / f"{key}.png"
    html_path = out_dir / f"{key}.html"

    if png_path.exists() and html_path.exists():
        return png_path, html_path

    last_err = None

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1400, "height": 900},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122 Safari/537.36"
        )
        page = context.new_page()

        # ✅ Bloquer ressources lourdes pour éviter que "networkidle" n'arrive jamais
        def route_filter(route):
            rtype = route.request.resource_type
            if rtype in ("image", "media", "font"):
                return route.abort()
            return route.continue_()

        page.route("**/*", route_filter)

        for attempt in range(retries + 1):
            try:
                # ✅ On n'attend plus networkidle
                page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)

                # ✅ Attente soft (au lieu de networkidle)
                page.wait_for_timeout(1500)

                # Si ça redirige vers un challenge / blocage, on prend quand même l’état de la page
                html_path.write_text(page.content(), encoding="utf-8")
                page.screenshot(path=str(png_path), full_page=True)

                context.close()
                browser.close()
                return png_path, html_path

            except PwTimeoutError as e:
                last_err = e
                # On tente quand même de sauver ce qu’on a
                try:
                    html_path.write_text(page.content(), encoding="utf-8")
                    page.screenshot(path=str(png_path), full_page=True)
                    context.close()
                    browser.close()
                    return png_path, html_path
                except Exception:
                    pass

                if attempt < retries:
                    time.sleep(2)
                else:
                    context.close()
                    browser.close()
                    raise RuntimeError(f"Timeout après {timeout_ms}ms sur {url}") from last_err



def gemini_extract_json(url: str, screenshot_path: Path, html_path: Path) -> dict:
    """Envoie screenshot+HTML à Gemini et récupère un JSON strict."""
    client = genai.Client(api_key=GEMINI_API_KEY)

    image_bytes = screenshot_path.read_bytes()
    html_text = html_path.read_text(encoding="utf-8")

    # On tronque l'HTML pour limiter la taille envoyée
    html_text = html_text[:12000]

    prompt = f"""
Tu es un extracteur de données pour des pages d'œuvres d'art.
Tu dois retourner UNIQUEMENT un JSON valide (aucun texte avant/après).

Règles:
- Si une info est absente: mets null (ou [] pour tags)
- confidence entre 0 et 1
- extraction_notes si ambiguïtés

URL: {url}

Schéma attendu:
{{
  "source_url": "string",
  "page_type": "artwork|artist|sale|unknown",
  "title": "string|null",
  "artist": "string|null",
  "year": "string|null",
  "medium": "string|null",
  "dimensions": "string|null",
  "estimate": "string|null",
  "hammer_price": "string|null",
  "currency": "string|null",
  "sale_date": "string|null",
  "sale_venue": "string|null",
  "description": "string|null",
  "summary": "string|null",
  "tags": ["string"],
  "confidence": 0.0,
  "extraction_notes": "string|null"
}}

HTML (bruit possible):
\"\"\"{html_text}\"\"\"
"""

    resp = client.models.generate_content(
        model=MODEL_NAME,
        contents=[
            prompt,
            types.Part.from_bytes(data=image_bytes, mime_type="image/png")
        ],
        config=types.GenerateContentConfig(
            temperature=0.1
        )
    )

    text = resp.text.strip()

    # Extraction robuste du JSON (au cas où Gemini ajoute du texte)
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError(f"Aucun JSON détecté dans la réponse Gemini. Réponse brute:\n{text[:500]}")

    data = json.loads(match.group())
    data["source_url"] = url
    return data


def append_jsonl(path: Path, obj: dict) -> None:
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def run(urls: list[str], delay_s: float = 2.0):
    WORKDIR.mkdir(parents=True, exist_ok=True)

    for i, url in enumerate(urls, 1):
        print(f"[{i}/{len(urls)}] {url}")
        try:
            png_path, html_path = take_screenshot_and_html(url, ASSETS_DIR)
            data = gemini_extract_json(url, png_path, html_path)
            append_jsonl(OUT_JSONL, data)
            print("  -> OK |", data.get("page_type"), "| confidence:", data.get("confidence"))
        except Exception as e:
            print("  -> ERREUR:", e)

        time.sleep(delay_s)


if __name__ == "__main__":
    # Mets ici des URLs précises (idéalement pages "œuvre" / "vente", pas juste homepage)
    URLS = [
        "https://www.artnet.com/",
    ]
    run(URLS)
