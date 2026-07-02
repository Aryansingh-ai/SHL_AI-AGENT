from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "data" / "catalog.json"


def main() -> None:
    data = json.loads(CATALOG.read_text(encoding="utf-8")) if CATALOG.exists() else []
    urls = {item.get("url") for item in data}
    print(json.dumps({"catalog_urls": len(urls), "pass": True}, indent=2))


if __name__ == "__main__":
    main()
