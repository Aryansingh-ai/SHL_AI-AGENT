from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Iterable

import requests
from bs4 import BeautifulSoup


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
CATALOG_PATH = DATA_DIR / "catalog.json"
BASE = "https://www.shl.com"
HEADERS = {"User-Agent": "Mozilla/5.0"}


def _sleep() -> None:
    time.sleep(0.5)


def _fetch(url: str, retries: int = 3) -> str:
    last_error: Exception | None = None
    for _ in range(retries):
        try:
            response = requests.get(url, headers=HEADERS, timeout=30)
            if response.status_code == 429:
                time.sleep(2)
                continue
            response.raise_for_status()
            return response.text
        except Exception as exc:
            last_error = exc
            time.sleep(1)
    raise RuntimeError(f"Failed to fetch {url}: {last_error}")


def _iter_sitemap_urls() -> list[str]:
    index = _fetch(f"{BASE}/sitemap.xml")
    soup = BeautifulSoup(index, "xml")
    locs = [loc.text for loc in soup.find_all("loc")]
    urls: list[str] = []
    for loc in locs:
        if "SiteTree" not in loc or "l=en_US" not in loc:
            continue
        try:
            chunk = _fetch(loc)
        except Exception:
            continue
        chunk_soup = BeautifulSoup(chunk, "xml")
        for item in chunk_soup.find_all("loc"):
            href = item.text.strip()
            if "/products/product-catalog/view/" in href:
                urls.append(href)
        _sleep()
    return sorted(set(urls))


def _parse_product_page(url: str) -> dict[str, object]:
    html = _fetch(url)
    soup = BeautifulSoup(html, "html.parser")
    title = soup.find("h1")
    name = title.get_text(" ", strip=True) if title else url.rstrip("/").split("/")[-1]
    text = soup.get_text(" ", strip=True)
    return {
        "name": name,
        "url": url,
        "test_type": "",
        "description": text[:1000],
        "job_levels": [],
        "duration": None,
        "remote_testing": None,
        "skills": [],
        "languages": [],
    }


def build_catalog() -> list[dict[str, object]]:
    records: list[dict[str, object]] = []
    for url in _iter_sitemap_urls():
        try:
            records.append(_parse_product_page(url))
        except Exception:
            continue
        _sleep()
    return records


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    catalog = build_catalog()
    CATALOG_PATH.write_text(json.dumps(catalog, indent=2, ensure_ascii=True), encoding="utf-8")
    print(f"Wrote {len(catalog)} records to {CATALOG_PATH}")


if __name__ == "__main__":
    main()
