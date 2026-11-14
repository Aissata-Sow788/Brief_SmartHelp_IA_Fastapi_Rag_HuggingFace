from functools import lru_cache
from transformers import pipeline
from app.config import VISION_MODEL
from PIL import Image, UnidentifiedImageError
import io


class ImageDecodeError(ValueError):
    pass


# Charge le modèle CLIP une seule fois (coûteux à recréer à chaque appel)
@lru_cache(maxsize=1)
def get_vision_pipeline():
    return pipeline("zero-shot-image-classification", model=VISION_MODEL)

# CLIP fonctionne nettement mieux en anglais (données d'entraînement majoritairement
# anglophones) : on garde les labels internes en anglais pour la précision du modèle,
# puis on les traduit vers un diagnostic en français exploitable par le RAG,
# en les faisant correspondre directement aux règles de la base de connaissances.
CANDIDATE_LABELS = {
    "broken or physically damaged product, cracks or shattered parts visible":
        "Produit cassé ou endommagé visible (fissures, éclats)",

    "product with scratches or wear consistent with normal use":
        "Trace d'usure normale ou dommage lié à une mauvaise manipulation",

    "product in good condition with no visible damage":
        "Produit en bon état, aucun dommage visible",

    "product missing an accessory or a part from the kit":
        "Pièce ou accessoire manquant",

    "wrong product delivered, different color or model than expected":
        "Mauvais article reçu (non conforme à la commande)",
}

# Labels qui correspondent à un défaut réel (sert à déterminer defaut_detecte).
# Le label "bon état" reste volontairement exclu de cette liste.
DEFECT_LABELS = {
    "broken or physically damaged product, cracks or shattered parts visible",
    "product with scratches or wear consistent with normal use",
    "product missing an accessory or a part from the kit",
    "wrong product delivered, different color or model than expected",
}


def classify_image(image_bytes: bytes) -> dict:
    """
    Analyse l'état visuel du produit à partir d'une photo.
    Note : cette fonction est synchrone (le pipeline transformers est bloquant,
    contrairement à un appel HTTP async) — ne pas utiliser 'await' dessus dans routes.py.
    """
    try:
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ImageDecodeError("Le fichier image est illisible ou corrompu.") from exc

    candidate_labels = list(CANDIDATE_LABELS.keys())
    results = get_vision_pipeline()(image, candidate_labels=candidate_labels)

    # results est trié par score décroissant, donc le premier élément est le meilleur match
    top_result = results[0]
    top_label = top_result["label"]
    confidence = round(top_result["score"], 2)

    return {
        "diagnostic": CANDIDATE_LABELS[top_label],
        "defaut_detecte": top_label in DEFECT_LABELS,
        "confidence": confidence,
    }

# def classify_image(image_bytes):
#     pipe = get_vision_pipeline()

#     # Convertit les octets bruts en image exploitable (gère le flux binaire proprement)
#     try:
#         image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
#     except Exception:
#         # Erreur générique (pas HTTPException) : routes.py se charge de la transformer en 400
#         raise ValueError("Le fichier image est corrompu ou illisible")

#     result = pipe(image)
#     return result


