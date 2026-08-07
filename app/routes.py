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
        # try/except global : toute erreur imprévue renvoie une 500 propre au lieu de planter
        try:
            transcribed_text = None

            #  Audio : validation + transcription ASR (Whisper) 
            if audio is not None:
                    if not audio.content_type.startswith("audio/"):
                        raise HTTPException(status_code=400, detail="Le fichier audio n'est pas valide")
                    audio_bytes = await audio.read()
                    transcribed_text = transcribe_audio(audio_bytes)
            #  Image : validation type + taille + classification zero-shot (CLIP) 
            image_diagnosis = None
            if image is not None:
                    if not image.content_type.startswith("image/"):
                        raise HTTPException(status_code=400, detail="Le fichier image n'est pas valide")
 
                    image_bytes = await image.read()
                    size_mo = len(image_bytes) / (1024 * 1024)
                    if size_mo > MAX_FILE_SIZE_MB:
                        raise HTTPException(status_code=400, detail=f"Fichier trop lourd ({size_mo:.2f} Mo). Limite : {MAX_FILE_SIZE_MB} Mo.")
 
                    # ValueError = image illisible/corrompue -> transformée en erreur HTTP propre
                    try:
                        image_diagnosis = classify_image(image_bytes)
                    except ValueError as e:
                        raise HTTPException(status_code=400, detail=str(e))
 
            # image_diagnosis est maintenant un dict {"diagnostic":..., "defaut_detecte":..., "confidence":...}
            # (et non plus une liste [{"label":..., "score":...}] comme l'ancien pipeline ViT)
            image_diagnosis_str = image_diagnosis["diagnostic"] if image_diagnosis else None
            
            #  RAG : texte saisi/transcrit + diagnostic image combinés pour la recherche 
            # Avant : seul texte_final (texte ou audio) alimentait la recherche, donc une photo
            # envoyée seule (sans texte ni message vocal) ne déclenchait jamais aucune recherche RAG.
            # On combine maintenant les deux signaux pour que le diagnostic visuel participe
            # aussi à la recherche de la règle applicable.
            matched_policy = None
            collection = build_index("app/documents/faq_cgv.txt")

            if text or transcribed_text:
                texte_final = text if text else transcribed_text
                matched_policy = search(texte_final, collection)


            elif image_diagnosis_str:
                matched_policy = search(image_diagnosis_str, collection)
 
            # Décision finale du statut + mise en forme de la réponse 
            proposed_status = determine_status(matched_policy, image_diagnosis)
            
 
            return TicketResponse(
                transcribed_text=transcribed_text,
                image_diagnosis=image_diagnosis_str,
                matched_policy=matched_policy,
                proposed_status=proposed_status
                )
        
        
        except HTTPException:
            raise  # on laisse passer nos propres erreurs 400, déjà gérées
          
 
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Erreur interne inattendue : {str(e)}")