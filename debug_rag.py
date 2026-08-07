"""
Script de debug à lancer manuellement (pas une route de l'API) pour inspecter
ce que le RAG retourne réellement, avec les distances pour CHAQUE règle,
pas juste la meilleure. Utile pour voir si le modèle différencie vraiment
les règles entre elles ou s'il renvoie toujours la même chose.

Lancer depuis la racine du projet : python debug_rag.py
"""

from app.services.rag_service import build_index

# force une lecture directe de la collection, en demandant TOUS les résultats (k=6)
collection = build_index("app/documents/faq_cgv.txt")

print(f"Nombre de règles indexées : {collection.count()}")
print()

test_queries = [
    "monitor",
    "Le produit est cassé et endommagé, usage intensif depuis 8 mois",
    "écran fissuré à la réception",
    "il manque une pièce dans le carton",
]

for query in test_queries:
    print(f"=== Requête : {query!r} ===")
    results = collection.query(query_texts=[query], n_results=6)

    docs = results["documents"][0]
    distances = results["distances"][0]

    for doc, dist in zip(docs, distances):
        # on affiche juste le début de chaque règle pour lisibilité
        preview = doc.replace("\n", " ")[:70]
        print(f"  distance={dist:.4f}  |  {preview}...")

    print()
