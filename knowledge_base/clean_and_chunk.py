# -*- coding: utf-8 -*-
"""
clean_and_chunk.py
Читает sources.csv, очищает HTML/текст из raw/,
разбивает на фрагменты и сохраняет chunks.jsonl + clean_text/*.txt
"""

import csv
import json
import re
from pathlib import Path

from bs4 import BeautifulSoup

# --- Настройки ---
BASE_DIR = Path(__file__).parent
RAW_DIR = BASE_DIR / "raw"
PROCESSED_DIR = BASE_DIR / "processed"
CLEAN_DIR = PROCESSED_DIR / "clean_text"
SOURCES_CSV = BASE_DIR / "sources.csv"
CHUNKS_JSONL = PROCESSED_DIR / "chunks.jsonl"

CHUNK_SIZE = 900
CHUNK_OVERLAP = 150

# --- Вспомогательные функции ---

def clean_html(html_text: str) -> str:
    soup = BeautifulSoup(html_text, "html.parser")
    for tag in soup(["script", "style", "noscript", "header", "footer", "nav", "aside"]):
        tag.decompose()

    # Пытаемся найти основной контейнер
    main = (soup.find("main") or
            soup.find("article") or
            soup.find("div", class_=re.compile(r"content|main", re.I)))
    if main:
        soup = main

    text = soup.get_text(separator="\n")
    lines = [line.strip() for line in text.splitlines()]
    lines = [line for line in lines if line]
    text = "\n".join(lines)
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()
def clean_html(html_text: str) -> str:
    soup = BeautifulSoup(html_text, "html.parser")
    for tag in soup(["script", "style", "noscript", "header", "footer", "nav", "aside"]):
        tag.decompose()

    main = (soup.find("main") or
            soup.find("article") or
            soup.find("div", class_=re.compile(r"content|main", re.I)))
    if main:
        soup = main

    text = soup.get_text(separator="\n")
    lines = [line.strip() for line in text.splitlines()]
    lines = [line for line in lines if line]
    text = "\n".join(lines)
    text = re.sub(r"[ \t]+", " ", text)
    
    # ✅ ФИЛЬТРАЦИЯ МУСОРА
    # Убираем JSON-объекты
    text = re.sub(r'\{[^}]*"image[^}]*\}', '', text)
    # Убираем PHP-объекты
    text = re.sub(r'stdClass Object \([^)]*\)', '', text)
    # Убираем HTML-теги (если остались)
    text = re.sub(r'<[^>]+>', '', text)
    # Убираем пустые строки
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    text = "\n".join(lines)
    
    return text.strip()

def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP):
    """Разбивает текст на фрагменты с перекрытием."""
    if not text:
        return []
    paragraphs = re.split(r"\n+", text)
    chunks = []
    current = ""
    for p in paragraphs:
        if len(current) + len(p) + 1 <= chunk_size:
            current = (current + "\n" + p).strip()
        else:
            if current:
                chunks.append(current)
            if len(p) > chunk_size:
                start = 0
                while start < len(p):
                    end = start + chunk_size
                    chunks.append(p[start:end])
                    start = end - overlap if end - overlap > start else end
            else:
                current = p
    if current:
        chunks.append(current)
    chunks = [c.strip() for c in chunks if len(c.strip()) >= 50]
    return chunks


def process_source(row):
    """Обрабатывает один источник по строке CSV."""
    sid = row["id"].strip()
    url = row["url"].strip()
    title = row["title"].strip()
    topic = row["topic"].strip()
    date_accessed = row.get("date_accessed", "").strip()
    date_published = row.get("date_published", "").strip()

    candidates = list(RAW_DIR.glob(f"{sid}_*"))
    if not candidates:
        print(f"[!] Нет файла для id={sid} ({title})")
        return []

    file_path = candidates[0]
    suffix = file_path.suffix.lower()
    raw_text = file_path.read_text(encoding="utf-8", errors="ignore")

    if suffix in (".html", ".htm"):
        text = clean_html(raw_text)
    else:
        text = raw_text

    clean_file = CLEAN_DIR / f"{sid}_{sid}_page.txt"
    clean_file.write_text(text, encoding="utf-8")

    chunks = chunk_text(text)
    result = []
    for idx, chunk in enumerate(chunks, start=1):
        result.append({
            "id": f"{sid}_chunk_{idx}",
            "text": chunk,
            "source_id": sid,
            "source_url": url,
            "title": title,
            "topic": topic,
            "date_accessed": date_accessed,
            "date_published": date_published,
        })
    print(f"[+] {sid} {title}: {len(chunks)} фрагментов")
    return result


def main():
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)

    if not SOURCES_CSV.exists():
        print(f"Файл {SOURCES_CSV} не найден")
        return

    all_chunks = []
    with SOURCES_CSV.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if not row.get("id"):
                continue
            all_chunks.extend(process_source(row))

    with CHUNKS_JSONL.open("w", encoding="utf-8") as f:
        for ch in all_chunks:
            f.write(json.dumps(ch, ensure_ascii=False) + "\n")

    print(f"\nГотово. Всего фрагментов: {len(all_chunks)}")
    print(f"Сохранено: {CHUNKS_JSONL}")


if __name__ == "__main__":
    main()