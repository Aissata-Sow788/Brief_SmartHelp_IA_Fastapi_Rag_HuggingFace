from functools import lru_cache
from transformers import pipeline
from app.config import WHISPER_MODEL

# Charge le modèle Whisper une seule fois (Singleton via @lru_cache)
@lru_cache(maxsize=1)
def get_whisper_pipeline():
    return pipeline("automatic-speech-recognition", model=WHISPER_MODEL)


def transcribe_audio(audio_bytes):
    pipe = get_whisper_pipeline() # récupérer le pipeline
    result = pipe(audio_bytes)  # appeler le pipeline avec l'audio → retourne {"text": "..."}
    return result["text"] # extraire uniquement le texte