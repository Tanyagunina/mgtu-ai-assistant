# -*- coding: utf-8 -*-
"""Расчёт метрик поиска и генерации по results.csv."""

import csv
from pathlib import Path

RESULTS = Path(__file__).parent / "results.csv"

def source_prefix(chunk_id: str) -> str:
    """Возвращает source_id из id вида '5_chunk_1' -> '5'."""
    if not chunk_id:
        return ""
    return chunk_id.split("_chunk_")[0]

def main():
    rows = []
    with RESULTS.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)

    total = len(rows)
    in_base = [r for r in rows if r.get("status", "").strip() == "in_base"]
    not_in_base = [r for r in rows if r.get("status", "").strip() in ("not_in_base", "off_topic")]

    # --- Метрики поиска (для in_base) ---
    hit_at_1 = 0
    hit_at_5 = 0
    mrr_sum = 0.0
    recall_at_5_sum = 0.0
    precision_at_5_sum = 0.0

    for r in in_base:
        relevant = r.get("relevant_chunk_id", "").strip()
        if not relevant:
            continue
        rel_src = source_prefix(relevant)

        # top-1
        top_id = r.get("top_chunk_id", "").strip()
        top_src = source_prefix(top_id)

        if top_src == rel_src and top_src != "":
            hit_at_1 += 1
            mrr_sum += 1.0

        # top-5 из поля top5_ids (если есть)
        top5_raw = r.get("top5_ids", "").strip()
        top5_ids = [x.strip() for x in top5_raw.split(";") if x.strip()] if top5_raw else []
        top5_srcs = [source_prefix(x) for x in top5_ids]

        if rel_src in top5_srcs:
            hit_at_5 += 1
            rank = top5_srcs.index(rel_src) + 1
            if rank > 1:  # если не на первом месте — добавляем MRR
                mrr_sum += 1.0 / rank

        # Recall@5: доля релевантных источников, найденных в top-5 (у нас 1 релевантный)
        if top5_srcs:
            recall_at_5_sum += 1.0 if rel_src in top5_srcs else 0.0
            # Precision@5: доля релевантных среди 5 (у нас 1 релевантный, если найден)
            precision_at_5_sum += (1.0 / 5.0) if rel_src in top5_srcs else 0.0

    n_search = len(in_base) or 1
    hit_rate_1 = hit_at_1 / n_search
    hit_rate_5 = hit_at_5 / n_search
    mrr = mrr_sum / n_search
    recall_at_5 = recall_at_5_sum / n_search
    precision_at_5 = precision_at_5_sum / n_search

    # --- Метрики генерации / отказов ---
    correct_refusals = 0
    hallucinations = 0
    for r in not_in_base:
        ans = r.get("bot_answer", "").lower()
        if ("нет информации" in ans) or ("не отвечаю" in ans) or ("только на вопросы о мгту" in ans):
            correct_refusals += 1
        else:
            hallucinations += 1

    refusal_rate = correct_refusals / (len(not_in_base) or 1)
    hallucination_rate = hallucinations / (len(not_in_base) or 1)

    print("=== Метрики поиска (in_base) ===")
    print(f"Сценариев in_base: {len(in_base)}")
    print(f"HitRate@1: {hit_rate_1:.3f}")
    print(f"HitRate@5: {hit_rate_5:.3f}")
    print(f"MRR: {mrr:.3f}")
    print(f"Recall@5: {recall_at_5:.3f}")
    print(f"Precision@5: {precision_at_5:.3f}")
    print()
    print("=== Метрики отказов (not_in_base + off_topic) ===")
    print(f"Сценариев без ответа: {len(not_in_base)}")
    print(f"Корректных отказов: {correct_refusals} ({refusal_rate:.3f})")
    print(f"Галлюцинаций: {hallucinations} ({hallucination_rate:.3f})")
    print()
    print(f"Всего сценариев: {total}")

if __name__ == "__main__":
    main()
