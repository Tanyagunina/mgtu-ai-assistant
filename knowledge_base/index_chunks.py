# -*- coding: utf-8 -*-
"""index_chunks.py — построение FAISS индекса с префиксами e5"""
import json
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

BASE_DIR = Path(__file__).parent
PROCESSED_DIR = BASE_DIR / "processed"
CHUNKS_JSONL = PROCESSED_DIR / "chunks.jsonl"
INDEX_DIR = PROCESSED_DIR / "faiss_index"
INDEX_PATH = INDEX_DIR / "index.faiss"
META_PATH = INDEX_DIR / "meta.jsonl"

MODEL_NAME = "intfloat/multilingual-e5-small"


def main():
    chunks = []
    with open(CHUNKS_JSONL, encoding="utf-8") as f:
        for line in f:
            chunks.append(json.loads(line))
    print(f"Загружено фрагментов: {len(chunks)}")

    print(f"Загружаю модель {MODEL_NAME}...")
    model = SentenceTransformer(MODEL_NAME)

    # ✅ КРИТИЧНО: префикс passage: для e5
    texts_with_prefix = ["passage: " + c["text"] for c in chunks]
    print("Считаю эмбеддинги...")
    embeddings = model.encode(
        texts_with_prefix,
        normalize_embeddings=True,
        show_progress_bar=True,
        batch_size=32,
    ).astype("float32")

    print(f"Размер эмбеддингов: {embeddings.shape}")

    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(embeddings)
    print(f"В индексе: {index.ntotal} векторов")

    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(INDEX_PATH))
    
    with open(META_PATH, "w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps({
                "id": c["id"],
                "source_url": c.get("source_url", ""),
                "title": c.get("title", ""),
                "topic": c.get("topic", ""),
                "text": c["text"],
            }, ensure_ascii=False) + "\n")

    print(f"Готово. Индекс: {INDEX_PATH}")
    print(f"Метаданные: {META_PATH}")


if __name__ == "__main__":
    main()