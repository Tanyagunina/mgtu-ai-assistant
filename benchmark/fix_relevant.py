# -*- coding: utf-8 -*-
"""Автоматически уточняет relevant_chunk_id по результатам поиска (top_chunk_id)."""

import csv
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
SCENARIOS = BASE_DIR / "scenarios.csv"
RESULTS = BASE_DIR / "results.csv"

def main():
    results = {}
    with RESULTS.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            results[row["id"]] = row

    rows = []
    with SCENARIOS.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        for row in reader:
            rows.append(row)

    updated = 0
    for row in rows:
        if row.get("status", "").strip() != "in_base":
            continue
        res = results.get(row["id"])
        if not res:
            continue

        bot_answer = res.get("bot_answer", "").lower()
        if ("нет информации" not in bot_answer) and ("не отвечаю" not in bot_answer):
            top_id = res.get("top_chunk_id", "").strip()
            if top_id and top_id != row.get("relevant_chunk_id", "").strip():
                row["relevant_chunk_id"] = top_id
                updated += 1
                print(f"[+] {row['id']}: {row['question'][:50]} -> {top_id}")

    with SCENARIOS.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nОбновлено relevant_chunk_id: {updated}")

if __name__ == "__main__":
    main()