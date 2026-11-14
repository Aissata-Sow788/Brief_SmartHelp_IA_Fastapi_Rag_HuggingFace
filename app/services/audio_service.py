import io
from functools import lru_cache

import av
import numpy as np
from transformers import pipeline
from app.config import WHISPER_MODEL

SAMPLE_RATE = 16000


class AudioDecodeError(ValueError):
    pass


# Charge le modèle Whisper une seule fois (Singleton via @lru_cache)
@lru_cache(maxsize=1)
def get_whisper_pipeline():
    return pipeline("automatic-speech-recognition", model=WHISPER_MODEL)


def transcribe_audio(audio_bytes: bytes) -> str:
    try:
        with av.open(io.BytesIO(audio_bytes)) as container:
            audio_stream = next(
                (stream for stream in container.streams if stream.type == "audio"),
                None,
            )
            if audio_stream is None:
                raise AudioDecodeError("Le fichier ne contient aucune piste audio.")

            resampler = av.AudioResampler(
                format="fltp",
                layout="mono",
                rate=SAMPLE_RATE,
            )
            frames = []
            for frame in container.decode(audio=audio_stream.index):
                frames.extend(resampler.resample(frame))
            frames.extend(resampler.resample(None))
    except (av.error.FFmpegError, EOFError) as exc:
        raise AudioDecodeError(
            "Le fichier audio est illisible ou son format n'est pas pris en charge."
        ) from exc

    if not frames:
        raise AudioDecodeError("Le fichier audio ne contient aucun son exploitable.")

    waveform = np.concatenate(
        [frame.to_ndarray().reshape(-1) for frame in frames]
    ).astype(np.float32, copy=False)

    result = get_whisper_pipeline()(
        {"raw": waveform, "sampling_rate": SAMPLE_RATE},
        generate_kwargs={"language": "french", "task": "transcribe"},
    )
    return result["text"]