import os
from dotenv import load_dotenv

# Charge les variables définies dans le fichier .env dans l'environnement système
load_dotenv()

# Nom du modèle Whisper utilisé pour l'ASR (transcription audio)
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "openai/whisper-small")

# Modèle CLIP utilisé pour la classification zéro-shot des images
VISION_MODEL = os.getenv("VISION_MODEL", "openai/clip-vit-base-patch32")

# Taille maximale autorisée pour un fichier uploadé (en Mo)
MAX_FILE_SIZE_MB = float(os.getenv("MAX_FILE_SIZE_MB", 5))

# Nom du modèle d'embeddings utilisé pour le RAG (recherche sémantique)
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "paraphrase-multilingual-MiniLM-L12-v2")