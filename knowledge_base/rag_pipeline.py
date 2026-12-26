# -*- coding: utf-8 -*-
"""RAG-пайплайн: поиск по базе + генерация ответа через Ollama."""

import os
os.environ["HF_HUB_OFFLINE"] = "1"

import requests
from search import Retriever

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "qwen2.5:3b"
TOP_K = 7

_retriever = None

def get_retriever():
    global _retriever
    if _retriever is None:
        _retriever = Retriever()
    return _retriever

def build_prompt(query: str, context_chunks: list) -> str:
    context = "\n\n---\n\n".join(
        f"[{i+1}] {c['title']}\n{c['text']}"
        for i, c in enumerate(context_chunks)
    )
    return f"""Ты — ИИ-ассистент студента МГТУ им. Г. И. Носова по имени СтудГид.

ЗАДАЧА: ответь на вопрос студента, опираясь ТОЛЬКО на КОНТЕКСТ ниже.

СТРОГИЕ ПРАВИЛА:
1. ОТВЕЧАЙ ТОЛЬКО если в контексте есть прямая информация по вопросу.
2. НЕ ВЫДУМЫВАЙ факты, цифры, даты, адреса, которых нет в контексте.
3. Если в контексте НЕТ информации по вопросу — напиши ТОЛЬКО: "В базе знаний нет информации по этому вопросу."
4. Если вопрос НЕ про МГТУ (погода, рецепты, политика) — напиши ТОЛЬКО: "Я отвечаю только на вопросы о МГТУ им. Г. И. Носова."
5. Пиши обычным текстом, без Markdown.

Контекст:
{context}

Вопрос студента: {query}

Ответ:"""

def ask_ollama(prompt: str) -> str:
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0.05, "num_predict": 512}
    }
    try:
        r = requests.post(OLLAMA_URL, json=payload, timeout=300)
        r.raise_for_status()
        return r.json().get("response", "").strip()
    except Exception as e:
        return f"[Ошибка LLM: {e}]"

def answer_question(query: str, k: int = TOP_K) -> dict:
    print(f"[DEBUG] answer_question: {query}")
    retriever = get_retriever()
    chunks = retriever.search(query, k=k)
    max_score = max((c["score"] for c in chunks), default=0)
    print(f"[DEBUG] поиск вернул {len(chunks)} фрагментов, max score={max_score:.4f}")

    # ✅ ПОРОГ 0.015 — отказ если поиск не нашёл ничего релевантного
    if not chunks or max_score < 0.015:
        return {
            "answer": "В базе знаний нет информации по этому вопросу.",
            "sources": [],
            "chunks": chunks,
        }

    prompt = build_prompt(query, chunks)
    answer = ask_ollama(prompt)

    # ✅ ПРОВЕРКА НА ГАЛЛЮЦИНАЦИИ: если LLM выдумал ответ
    answer_lower = answer.lower()
    hallucination_markers = [
        "не знаю", "нет информации", "не могу найти",
        "в базе нет", "не удалось найти", "к сожалению",
        "в предоставленном контексте", "в контексте нет"
    ]
    if any(marker in answer_lower for marker in hallucination_markers):
        return {
            "answer": "В базе знаний нет информации по этому вопросу.",
            "sources": [],
            "chunks": chunks,
        }

    sources = []
    seen = set()
    for c in chunks:
        if c.get("source_url") and c["source_url"] not in seen:
            seen.add(c["source_url"])
            sources.append({"title": c["title"], "url": c["source_url"]})

    return {"answer": answer, "sources": sources, "chunks": chunks}