from functools import lru_cache
from transformers import pipeline
from app.config import VISION_MODEL
from PIL import Image
import io



@lru_cache(maxsize=1)
def get_vision_pipeline():
    return pipeline("image-classification", model=VISION_MODEL)


def classify_image(image_bytes):
    pipe = get_vision_pipeline()

    try:
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")

    except Exception:
        raise ValueError("Le fichier image est corrompu ou illisible")
    
    result = pipe(image)
    return result


