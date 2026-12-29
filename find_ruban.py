import json

chunks = [json.loads(l) for l in open('knowledge_base/processed/chunks.jsonl', encoding='utf-8')]
ruban = [c for c in chunks if 'рубан' in c['text'].lower()]
terentev = [c for c in chunks if 'терентьев' in c['text'].lower()]

print(f"Фрагментов про Рубана: {len(ruban)}")
print(f"Фрагментов про Терентьева: {len(terentev)}")

if ruban:
    print("\n=== Рубан (первые 2) ===")
    for c in ruban[:2]:
        print(f"ID: {c['id']}, Title: {c['title']}")
        print(f"Source: {c.get('source_url', 'N/A')}")
        print(f"Text: {c['text'][:200]}\n")

if terentev:
    print("\n=== Терентьев (первые 2) ===")
    for c in terentev[:2]:
        print(f"ID: {c['id']}, Title: {c['title']}")
        print(f"Source: {c.get('source_url', 'N/A')}")
        print(f"Text: {c['text'][:200]}\n")