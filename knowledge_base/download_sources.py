# -*- coding: utf-8 -*-
"""Скачивает HTML-страницы из sources.csv в raw/ (с обходом SSL)."""

import csv
import time
from pathlib import Path
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_DIR = Path(__file__).parent
RAW_DIR = BASE_DIR / "raw"
SOURCES_CSV = BASE_DIR / "sources.csv"

RAW_DIR.mkdir(exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/120.0 Safari/537.36"
}

with SOURCES_CSV.open(encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        sid = row["id"].strip()
        url = row["url"].strip()
        if not url:
            continue
        out = RAW_DIR / f"{sid}_page.html"
        if out.exists():
            print(f"[=] Уже есть: {out.name}")
            continue
        try:
            r = requests.get(url, headers=HEADERS, timeout=30, verify=False)
            r.raise_for_status()
            out.write_text(r.text, encoding="utf-8")
            print(f"[+] Скачано: {url} -> {out.name}")
        except Exception as e:
            print(f"[!] Ошибка {url}: {e}")
        time.sleep(1)