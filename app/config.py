import os
from dotenv import load_dotenv

load_dotenv()

WHISPER_MODEL = os.getenv("WHISPER_MODEL", "openai/whisper-small")

VISION_MODEL = os.getenv("VISION_MODEL", "google/vit-base-patch16-224")

# Taille maximale autorisée pour un fichier uploadé (en Mo)
MAX_FILE_SIZE_MB = float(os.getenv("MAX_FILE_SIZE_MB", 5))

EMBEDDING_MODEL= os.getenv("EMBEDDING_MODEL", "paraphrase-multilingual-MiniLM-L12-v2")