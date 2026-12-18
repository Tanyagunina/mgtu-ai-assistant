# -*- coding: utf-8 -*-
"""Гибридный поиск: FAISS (эмбеддинги) + BM25 (лексика) с RRF-слиянием."""

import json
import re
from pathlib import Path
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer
from rank_bm25 import BM25Okapi

BASE_DIR = Path(__file__).parent
INDEX_DIR = BASE_DIR / "processed" / "faiss_index"
CHUNKS_JSONL = BASE_DIR / "processed" / "chunks.jsonl"
MODEL_NAME = "intfloat/multilingual-e5-small"

def tokenize(text: str):
    # Простая токенизация: слова в нижнем регистре, длина >= 2
    return re.findall(r"[а-яёa-z0-9]{2,}", text.lower())

class Retriever:
    def __init__(self):
        self.index = faiss.read_index(str(INDEX_DIR / "index.faiss"))
        self.meta = []
        with (INDEX_DIR / "meta.jsonl").open(encoding="utf-8") as f:
            for line in f:
                self.meta.append(json.loads(line))
        self.model = SentenceTransformer(MODEL_NAME)

        # BM25 по тем же чанкам
        self.corpus_tokens = [tokenize(m["text"]) for m in self.meta]
        self.bm25 = BM25Okapi(self.corpus_tokens)

    def search(self, query: str, k: int = 7):
        # --- FAISS ---
        q_emb = self.model.encode([f"query: {query}"], normalize_embeddings=True)
        q_emb = np.array(q_emb).astype("float32")
        faiss_scores, faiss_idxs = self.index.search(q_emb, k * 2)  # берём с запасом
        faiss_ranked = [(int(i), float(s)) for s, i in zip(faiss_scores[0], faiss_idxs[0]) if i != -1]

        # --- BM25 ---
        q_tokens = tokenize(query)
        bm25_scores = self.bm25.get_scores(q_tokens)
        bm25_idxs = np.argsort(bm25_scores)[::-1][:k * 2]
        bm25_ranked = [(int(i), float(bm25_scores[i])) for i in bm25_idxs if bm25_scores[i] > 0]

        # --- RRF-слияние ---
        rrf = {}
        for rank, (idx, _) in enumerate(faiss_ranked):
            rrf[idx] = rrf.get(idx, 0.0) + 1.0 / (60 + rank + 1)
        for rank, (idx, _) in enumerate(bm25_ranked):
            rrf[idx] = rrf.get(idx, 0.0) + 1.0 / (60 + rank + 1)

        # Сортируем по RRF
        merged = sorted(rrf.items(), key=lambda x: x[1], reverse=True)[:k]

        results = []
        for idx, score in merged:
            m = self.meta[idx]
            results.append({
                "score": float(score),
                "id": m["id"],
                "title": m["title"],
                "source_url": m["source_url"],
                "topic": m["topic"],
                "text": m["text"],
            })
        return results

if __name__ == "__main__":
    r = Retriever()
    for q in [
        "Какие виды стипендий есть в МГТУ?",
        "Где находится общежитие?",
        "Как узнать расписание занятий?",
    ]:
        print(f"\n=== Вопрос: {q}")
        for res in r.search(q, k=3):
            print(f"[{res['score']:.3f}] {res['title']} ({res['source_url']})")