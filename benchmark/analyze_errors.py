# -*- coding: utf-8 -*-
"""Анализ ошибок поиска: где top_chunk_id не совпал с relevant_chunk_id."""

import csv
from pathlib import Path

RESULTS = Path(__file__).parent / "results.csv"

def source_prefix(chunk_id: str) -> str:
    if not chunk_id:
        return ""
    return chunk_id.split("_chunk_")[0]

def main():
    rows = []
    with RESULTS.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows.append(row)

    in_base = [r for r in rows if r.get("status", "").strip() == "in_base"]
    errors = []
    for r in in_base:
        rel = r.get("relevant_chunk_id", "").strip()
        top = r.get("top_chunk_id", "").strip()
        if not rel:
            continue
        if source_prefix(rel) != source_prefix(top):
            errors.append(r)

    print(f"Всего in_base: {len(in_base)}")
    print(f"Ошибок поиска (top-1 не тот источник): {len(errors)}\n")

    for r in errors:
        print(f"[{r['id']}] {r['question']}")
        print(f"    relevant: {r.get('relevant_chunk_id')}")
        print(f"    top:      {r.get('top_chunk_id')} (score={r.get('top_score')})")
        print(f"    answer:   {r.get('bot_answer','')[:150]}...")
        print()

if __name__ == "__main__":
    main()