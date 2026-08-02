from app.services.audio_service import transcribe_audio

with open("test_audio.wav", "rb") as f:
    audio_bytes = f.read()

texte = transcribe_audio(audio_bytes)
print(texte)