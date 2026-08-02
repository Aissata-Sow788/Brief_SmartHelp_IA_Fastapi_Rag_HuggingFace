from functools import lru_cache
from sentence_transformers import SentenceTransformer
import numpy as np
from app.config import EMBEDDING_MODEL

# lit et découpe le document CGV en règles individuelles
def load_chunks(filepath):
    with open(filepath, encoding="utf-8") as f:
        content = f.read()
    chunks = content.split("- Règle ")

    chunks_propres = []
    for chunk in chunks:
        netoye_chunk = "- Règle " + chunk.split("\n\n---")[0]
        chunks_propres.append(netoye_chunk)
    return chunks_propres

# charge le modèle d'embeddings une seule fois
@lru_cache(maxsize=1)
def get_embedder():
    return SentenceTransformer(EMBEDDING_MODEL)

# transforme toutes les règles en vecteurs
@lru_cache(maxsize=1)
def build_index(chunking):
    chunks = load_chunks(chunking)
    extrait = chunks[1:]
    embedder = get_embedder()
    vectors = embedder.encode(extrait)
    return vectors, extrait

# trouve la règle la plus proche sémantiquement d'une question donnée
def search(query, vectors, chunks, k=1):
    embedder = get_embedder()
    query_vector = embedder.encode([query])[0]
    scores = []
    for vector in vectors:
        score = cosine_similarity(query_vector, vector)
        scores.append(score)
    cet_index = np.argmax(scores)
    return chunks[cet_index]

# la fonction mathématique de comparaison
def cosine_similarity(a, b):
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))
    

