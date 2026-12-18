import os
os.environ["HF_HUB_OFFLINE"] = "1"# -*- coding: utf-8 -*-
"""Строит эмбеддинги для chunks.jsonl и сохраняет FAISS-индекс."""

import json
from pathlib import Path
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

BASE_DIR = Path(__file__).parent
CHUNKS_JSONL = BASE_DIR / "processed" / "chunks.jsonl"
INDEX_DIR = BASE_DIR / "processed" / "faiss_index"
INDEX_DIR.mkdir(parents=True, exist_ok=True)

MODEL_NAME = "intfloat/multilingual-e5-small"  # компактная, хорошо знает русский

def main():
    # Загружаем фрагменты
    chunks = []
    with CHUNKS_JSONL.open(encoding="utf-8") as f:
        for line in f:
            chunks.append(json.loads(line))
    print(f"Загружено фрагментов: {len(chunks)}")

    # Загружаем модель
    print(f"Загружаю модель {MODEL_NAME}...")
    model = SentenceTransformer(MODEL_NAME)

    # Готовим тексты (для E5 нужен префикс "passage: ")
    texts = [f"passage: {c['text']}" for c in chunks]
    print("Считаю эмбеддинги...")
    embeddings = model.encode(texts, show_progress_bar=True, normalize_embeddings=True)
    embeddings = np.array(embeddings).astype("float32")
    print(f"Размер эмбеддингов: {embeddings.shape}")

    # Строим FAISS (inner product = cosine similarity при нормализованных векторах)
    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(embeddings)
    print(f"В индексе: {index.ntotal} векторов")

    # Сохраняем индекс и метаданные
    faiss.write_index(index, str(INDEX_DIR / "index.faiss"))
    meta_path = INDEX_DIR / "meta.jsonl"
    with meta_path.open("w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps({
                "id": c["id"],
                "source_url": c.get("source_url", ""),
                "title": c.get("title", ""),
                "topic": c.get("topic", ""),
                "text": c["text"],
            }, ensure_ascii=False) + "\n")

    print(f"Готово. Индекс: {INDEX_DIR / 'index.faiss'}")
    print(f"Метаданные: {meta_path}")

if __name__ == "__main__":
    main()