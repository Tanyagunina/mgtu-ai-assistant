# -*- coding: utf-8 -*-
"""Автоматически подставляет relevant_chunk_id в scenarios.csv для in_base."""

import csv
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
SCENARIOS = BASE_DIR / "scenarios.csv"
CHUNKS = BASE_DIR.parent / "knowledge_base" / "processed" / "chunks.jsonl"

def normalize_url(url: str) -> str:
    url = url.strip().lower()
    if url.endswith("/"):
        url = url[:-1]
    return url

def main():
    # Загружаем чанки: список (id, source_url)
    chunks = []
    with CHUNKS.open(encoding="utf-8") as f:
        for line in f:
            obj = json.loads(line)
            chunks.append({
                "id": obj["id"],
                "source_url": normalize_url(obj.get("source_url", "")),
                "text": obj.get("text", ""),
            })
    print(f"Загружено чанков: {len(chunks)}")

    # Читаем scenarios.csv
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
        if row.get("relevant_chunk_id", "").strip():
            continue  # уже размечено

        expected = normalize_url(row.get("expected_source", ""))
        if not expected:
            continue

        # Ищем чанк с совпадающим source_url
        matched = [c for c in chunks if c["source_url"] == expected]
        if not matched:
            # Пробуем по подстроке (если URL отличается www/слешем)
            matched = [c for c in chunks if expected in c["source_url"] or c["source_url"] in expected]

        if matched:
            # Берём первый чанк (можно улучшить: искать по ключевым словам вопроса)
            row["relevant_chunk_id"] = matched[0]["id"]
            updated += 1
            print(f"[+] {row['id']}: {row['question'][:50]} -> {matched[0]['id']}")
        else:
            print(f"[!] {row['id']}: не найден чанк для {expected}")

    # Сохраняем обратно
    with SCENARIOS.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nОбновлено сценариев: {updated}")

if __name__ == "__main__":
    main()