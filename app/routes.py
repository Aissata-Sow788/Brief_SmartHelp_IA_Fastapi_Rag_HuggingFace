from app.schemas import TicketResponse
from fastapi import APIRouter, UploadFile, File, Form
from typing import Optional
from fastapi import HTTPException
from app.services.audio_service import transcribe_audio
from app.config import MAX_FILE_SIZE_MB
from app.services.image_service import classify_image
from app.services.rag_service import build_index, search
from app.services.ticket_service import determine_status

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

        image_diagnosis = None
        if image is not None:
                print("image bien reçu")
                if not image.content_type.startswith("image/"):
                    raise HTTPException(status_code=400, detail="Le fichier image n'est pas valide")

                image_bytes = await image.read()
                size_mo = len(image_bytes) / (1024 * 1024)

                if size_mo >  MAX_FILE_SIZE_MB:
                    raise HTTPException(status_code=400, detail=f"Fichier trop lourd ({size_mo:.2f} Mo). Limite : {MAX_FILE_SIZE_MB} Mo.")
                try:
                    img = classify_image(image_bytes)
                except ValueError as e:
                    raise HTTPException(status_code=400, detail=str(e))
                image_diagnosis = img
            

        if text is not None:
                print("text bien reçu")

        matched_policy = None
        texte_final = text if text else transcribed_text
        if texte_final is not None:
              vectors, chunks_rag = build_index("app/documents/faq_cgv.txt")
              matched_policy = search(texte_final, vectors, chunks_rag)


        proposed_status = determine_status(matched_policy, image_diagnosis)
        image_diagnosis_str = image_diagnosis[0]["label"] if image_diagnosis else None
        

        return TicketResponse(
            transcribed_text=transcribed_text,
            image_diagnosis=image_diagnosis_str,   
            matched_policy=matched_policy,
            proposed_status=proposed_status
            )



       
       
                