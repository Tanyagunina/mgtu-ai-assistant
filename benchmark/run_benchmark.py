# -*- coding: utf-8 -*-
"""Прогоняет сценарии из scenarios.csv через RAG и сохраняет результаты."""

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "knowledge_base"))

from rag_pipeline import answer_question

SCENARIOS = Path(__file__).parent / "scenarios.csv"
RESULTS = Path(__file__).parent / "results.csv"

def main():
    rows = []
    with SCENARIOS.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        scenarios = list(reader)

    for row in scenarios:
        q = row["question"].strip()
        print(f"\n[{row['id']}] {q}")
        res = answer_question(q)
        chunks = res.get("chunks", [])
        top_id = chunks[0]["id"] if chunks else ""
        top_score = chunks[0]["score"] if chunks else 0.0
        top5_ids = ";".join(c["id"] for c in chunks[:5])
        top5_scores = ";".join(f"{c['score']:.3f}" for c in chunks[:5])

        row_out = dict(row)
        row_out["bot_answer"] = res["answer"]
        row_out["bot_sources"] = "; ".join(s["url"] for s in res.get("sources", []))
        row_out["top_chunk_id"] = top_id
        row_out["top_score"] = f"{top_score:.3f}"
        row_out["top5_ids"] = top5_ids
        row_out["top5_scores"] = top5_scores
        rows.append(row_out)

    fieldnames = list(rows[0].keys()) if rows else []
    with RESULTS.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nГотово. Результаты: {RESULTS}")

if __name__ == "__main__":
    main()