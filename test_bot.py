import sys
from pathlib import Path

# Добавляем knowledge_base в путь (как в botvk_bot.py)
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "knowledge_base"))

from rag_pipeline import answer_question

# Тестовые вопросы
questions = [
    "какие виды есть стипендии",
    "какие институты есть в МГТУ",
    "кто ректор",
    "какая погода",
    "где находится столовая",
]

for q in questions:
    print(f"\n{'='*60}")
    print(f"Вопрос: {q}")
    print('='*60)
    r = answer_question(q)
    print(f"ОТВЕТ: {r['answer'][:300]}")
    print(f"ИСТОЧНИКИ: {[s['title'] for s in r['sources']]}")