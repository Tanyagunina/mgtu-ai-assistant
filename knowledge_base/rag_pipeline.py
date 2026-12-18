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
        f"[{i+1}] {c['title']} ({c['source_url']})\n{c['text']}"
        for i, c in enumerate(context_chunks)
    )
    return f"""Ты — ИИ-ассистент студента МГТУ им. Г. И. Носова.
Отвечай на вопрос, используя приведённый ниже контекст.
Если в контексте есть информация по вопросу — обязательно используй её и дай ответ.
Если вопрос НЕ про МГТУ (погода, рецепты, политика и т.п.) — скажи: «Я отвечаю только на вопросы о МГТУ им. Г. И. Носова. В базе знаний нет информации по этому вопросу.»
Только если в контексте совсем нет нужных сведений — скажи: «В базе знаний нет информации по этому вопросу».
Не придумывай факты, которых нет в контексте.
Не используй Markdown (**, ##, ` и т.п.) — пиши обычным текстом.
В конце укажи источники.

Контекст:
{context}

Вопрос: {query}

Ответ:"""

def ask_ollama(prompt: str) -> str:
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0.1, "num_predict": 512}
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
    print(f"[DEBUG] поиск вернул {len(chunks)} фрагментов, max score={max((c['score'] for c in chunks), default=0):.3f}")

    if not chunks or all(c["score"] < 0.015 for c in chunks):
        return {"answer": "В базе знаний нет информации по этому вопросу.", "sources": [], "chunks": chunks}

    prompt = build_prompt(query, chunks)
    answer = ask_ollama(prompt)

    sources = []
    seen = set()
    for c in chunks:
        if c["source_url"] not in seen:
            seen.add(c["source_url"])
            sources.append({"title": c["title"], "url": c["source_url"]})

    return {"answer": answer, "sources": sources, "chunks": chunks}