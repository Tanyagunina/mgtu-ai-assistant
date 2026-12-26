import json

chunks = [json.loads(l) for l in open('knowledge_base/processed/chunks.jsonl', encoding='utf-8')]

# Ищем фрагменты про стипендии БЕЗ мусора
clean = []
dirty = []
for c in chunks:
    if 'стипенд' in c['text'].lower():
        # Мусор: содержит JSON, PHP-объекты, HTML-теги
        if any(marker in c['text'] for marker in ['stdClass', '{"image', '<div', '<span']):
            dirty.append(c)
        else:
            clean.append(c)

print(f"Всего про стипендии: {len(clean) + len(dirty)}")
print(f"Чистых: {len(clean)}")
print(f"Мусорных: {len(dirty)}")

print("\n=== ЧИСТЫЕ фрагменты (первые 3) ===")
for c in clean[:3]:
    print(f"\n--- {c['title']} (source: {c.get('source_url', 'N/A')}) ---")
    print(c['text'][:400])