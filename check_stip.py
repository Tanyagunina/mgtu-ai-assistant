import json

chunks = [json.loads(l) for l in open('knowledge_base/processed/chunks.jsonl', encoding='utf-8')]
stol = [c for c in chunks if 'стипенд' in c['text'].lower()]
print(f"Найдено {len(stol)} фрагментов про стипендии")
for c in stol[:5]:
    print(f"\n--- {c['title']} ---")
    print(c['text'][:300])