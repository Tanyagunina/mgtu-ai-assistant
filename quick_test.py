import sys
sys.path.insert(0, "knowledge_base")
from rag_pipeline import answer_question

for q in ["кто такой рубан", "кто такая Масленникова",
          "какие виды есть стипендии", "какая погода в Москве"]:
    r = answer_question(q)
    print(f"\n>>> {q}\n{r['answer'][:200]}\nисточники: {[s['title'] for s in r['sources']]}")