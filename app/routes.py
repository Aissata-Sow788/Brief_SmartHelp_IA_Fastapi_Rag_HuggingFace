from app.schemas import TicketResponse
from fastapi import APIRouter, UploadFile, File, Form
from typing import Optional
from fastapi import HTTPException
from app.services.audio_service import transcribe_audio

router = APIRouter()

@router.post("/support-ticket")
async def support_ticket(audio: Optional[UploadFile] = File(None), 
                         image: Optional[UploadFile] = File(None), 
                         text: Optional[str] = Form(None)):
        transcribed_text = None
        
        if audio is not None:
                print("audio bien reçu")
                if not audio.content_type.startswith("audio/"):
                    raise HTTPException(status_code=400, detail="Le fichier audio n'est pas valide")
                audio_bytes = await audio.read()
                texte = transcribe_audio(audio_bytes)
                transcribed_text = texte

        if image is not None:
                print("image bien reçu")
                if not image.content_type.startswith("image/"):
                    raise HTTPException(status_code=400, detail="Le fichier image n'est pas valide")
            

        if text is not None:
                print("text bien reçu")


        return {"audio_filename": audio.filename if audio else None, 
                "image_filename": image.filename if image else None,
                "text_received": text if text else None,
                "transcribed_text": transcribed_text if transcribed_text else None  }
                