from functools import lru_cache
from transformers import pipeline
from app.config import VISION_MODEL
from PIL import Image
import io


# Charge le modèle ViT une seule fois (coûteux à recréer à chaque appel)
@lru_cache(maxsize=1)
def get_vision_pipeline():
    return pipeline("image-classification", model=VISION_MODEL)


def classify_image(image_bytes):
    pipe = get_vision_pipeline()

    # Convertit les octets bruts en image exploitable (gère le flux binaire proprement)
    try:
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    except Exception:
        # Erreur générique (pas HTTPException) : routes.py se charge de la transformer en 400
        raise ValueError("Le fichier image est corrompu ou illisible")

    result = pipe(image)
    return result