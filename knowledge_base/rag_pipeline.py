# -*- coding: utf-8 -*-
"""RAG-пайплайн: поиск по базе + генерация ответа через Ollama."""

import os
os.environ["HF_HUB_OFFLINE"] = "1"

import requests
import re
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
1. ОТВЕЧАЙ только если в контексте есть информация ИМЕННО по этому вопросу.
2. Если в контексте есть другая информация (про других людей, другие темы) — НЕ используй её для ответа на этот вопрос. Не подставляй лишние имена и факты.
3. Если в контексте НЕТ ответа на этот конкретный вопрос — напиши ТОЛЬКО: "В базе знаний нет информации по этому вопросу."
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

def _tokens(s: str) -> set:
    """Значимые слова (длина >= 3) в нижнем регистре."""
    return set(re.findall(r"[а-яёa-z0-9]{3,}", s.lower()))

def answer_question(query: str, k: int = TOP_K) -> dict:
    print(f"[DEBUG] answer_question: {query}")
    retriever = get_retriever()
    chunks = retriever.search(query, k=k)
    max_score = max((c["score"] for c in chunks), default=0)
    print(f"[DEBUG] поиск вернул {len(chunks)} фрагментов, max score={max_score:.4f}")

    # 1) Порог по score (чуть выше, чтобы отсеять шум)
    if not chunks or max_score < 0.02:
        return {"answer": "В базе знаний нет информации по этому вопросу.",
                "sources": [], "chunks": chunks}

    # 2) Лексический фильтр: оставляем только фрагменты, где реально
    #    встречаются значимые слова из вопроса
    q_tokens = _tokens(query)
    relevant = [c for c in chunks if q_tokens & _tokens(c["text"])]
    print(f"[DEBUG] после лекс. фильтра осталось {len(relevant)} фрагментов")
    if not relevant:
        return {"answer": "В базе знаний нет информации по этому вопросу.",
                "sources": [], "chunks": chunks}

    prompt = build_prompt(query, relevant)
    answer = ask_ollama(prompt)

    # 3) Проверка на галлюцинации/отказ LLM
    a = answer.lower()
    if any(m in a for m in ["не знаю", "нет информации", "не могу найти",
                            "в базе нет", "не удалось найти", "к сожалению",
                            "в контексте нет", "в предоставленном"]):
        return {"answer": "В базе знаний нет информации по этому вопросу.",
                "sources": [], "chunks": relevant}

    sources, seen = [], set()
    for c in relevant:
        if c.get("source_url") and c["source_url"] not in seen:
            seen.add(c["source_url"])
            sources.append({"title": c["title"], "url": c["source_url"]})
    return {"answer": answer, "sources": sources, "chunks": relevant}