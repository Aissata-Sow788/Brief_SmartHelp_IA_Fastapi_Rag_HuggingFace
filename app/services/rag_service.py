from functools import lru_cache
import hashlib
from pathlib import Path
import chromadb
from chromadb.utils import embedding_functions

from app.config import EMBEDDING_MODEL

PROJECT_ROOT = Path(__file__).resolve().parents[2]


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


def get_policy_by_id(filepath, rule_id):
    prefix = f"- Règle {rule_id} "
    for policy in load_chunks(filepath):
        if policy.startswith(prefix):
            return policy
    raise ValueError(f"La règle {rule_id} est absente de la base de connaissances.")


# Initialise le client ChromaDB une seule fois
@lru_cache(maxsize=1)
def get_chroma_client():
    return chromadb.PersistentClient(path=str(PROJECT_ROOT / "chroma_db"))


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
    model_hash = hashlib.sha256(EMBEDDING_MODEL.encode("utf-8")).hexdigest()[:12]

    collection = client.get_or_create_collection(
        name=f"faq_cgv_{model_hash}",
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
def search(query, collection, k=3):
    results = collection.query(
        query_texts=[query],
        n_results=k
    )

    print(results)

    if not results["documents"] or not results["documents"][0]:
        return None

    return results["documents"][0][0]