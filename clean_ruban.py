import json

# Читаем все фрагменты
chunks = [json.loads(l) for l in open('knowledge_base/processed/chunks.jsonl', encoding='utf-8')]

# Удаляем фрагменты, где есть Рубан, но нет Терентьева
clean = []
removed = 0
for c in chunks:
    text_lower = c['text'].lower()
    if 'рубан' in text_lower and 'терентьев' not in text_lower:
        removed += 1
        print(f"Удалён: {c['id']} - {c['title']}")
        continue
    clean.append(c)

print(f"\nБыло: {len(chunks)} фрагментов")
print(f"Стало: {len(clean)} фрагментов")
print(f"Удалено: {removed} устаревших фрагментов про Рубана")

# Сохраняем
with open('knowledge_base/processed/chunks.jsonl', 'w', encoding='utf-8') as f:
    for c in clean:
        f.write(json.dumps(c, ensure_ascii=False) + '\n')

print("\nГотово. Теперь переиндексируйте:")
print("python knowledge_base/index_chunks.py")