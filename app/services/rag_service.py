from functools import lru_cache
from sentence_transformers import SentenceTransformer
import numpy as np
from app.config import EMBEDDING_MODEL


# Lit le document CGV et le découpe en chunks (un chunk = une règle nettoyée)
def load_chunks(filepath):
    with open(filepath, encoding="utf-8") as f:
        content = f.read()
    chunks = content.split("- Règle ")

    # Retire les résidus de section ("---", titre suivant) collés en fin de chunk
    chunks_propres = []
    for chunk in chunks:
        netoye_chunk = "- Règle " + chunk.split("\n\n---")[0]
        chunks_propres.append(netoye_chunk)
    return chunks_propres


# Charge le modèle d'embeddings une seule fois (coûteux à recréer à chaque appel)
@lru_cache(maxsize=1)
def get_embedder():
    return SentenceTransformer(EMBEDDING_MODEL)


# Transforme toutes les règles en vecteurs numériques (embeddings)
# @lru_cache : évite de recalculer les embeddings à chaque requête HTTP
@lru_cache(maxsize=1)
def build_index(chunking):
    chunks = load_chunks(chunking)
    extrait = chunks[1:]  # on exclut le 1er élément : l'en-tête du document, pas une règle
    embedder = get_embedder()
    vectors = embedder.encode(extrait)
    return vectors, extrait


# Trouve la règle la plus proche sémantiquement de la question du client
def search(query, vectors, chunks, k=1):
    embedder = get_embedder()
    query_vector = embedder.encode([query])[0]

    # Score de similarité entre la question et chaque règle indexée
    scores = []
    for vector in vectors:
        score = cosine_similarity(query_vector, vector)
        scores.append(score)

    cet_index = np.argmax(scores)  # index du meilleur score
    return chunks[cet_index]


# Mesure la proximité sémantique entre deux vecteurs (proche de 1 = très similaire)
def cosine_similarity(a, b):
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))