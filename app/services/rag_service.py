from functools import lru_cache
import chromadb
from chromadb.utils import embedding_functions

from app.config import EMBEDDING_MODEL


# Charge le document et le découpe en règles
def load_chunks(filepath):
    with open(filepath, encoding="utf-8") as f:
        content = f.read()

    # Découpage
    chunks = content.split("- Règle ")

    chunks_propres = []
    for chunk in chunks[1:]:  # Ignore l'en-tête
        chunk = "- Règle " + chunk.split("\n\n---")[0].strip()
        chunks_propres.append(chunk)

    return chunks_propres


# Initialise le client ChromaDB une seule fois
@lru_cache(maxsize=1)
def get_chroma_client():
    return chromadb.PersistentClient(path="./chroma_db")


# Charge le modèle d'embeddings une seule fois
@lru_cache(maxsize=1)
def get_embedding_function():
    return embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name=EMBEDDING_MODEL
    )


# Crée ou récupère la collection ChromaDB
@lru_cache(maxsize=1)
def build_index(filepath):
    client = get_chroma_client()

    collection = client.get_or_create_collection(
        name="faq_cgv",
        embedding_function=get_embedding_function()
    )

    # Indexe les règles uniquement si la collection est vide
    if collection.count() == 0:
        chunks = load_chunks(filepath)

        collection.add(
            ids=[f"chunk_{i}" for i in range(len(chunks))],
            documents=chunks
        )

    return collection


# Recherche la règle la plus pertinente
def search(query, collection, k=1):
    results = collection.query(
        query_texts=[query],
        n_results=k
    )

    # Aucun résultat trouvé
    if not results["documents"] or not results["documents"][0]:
        return None

    # Retourne la meilleure correspondance
    return results["documents"][0][0]