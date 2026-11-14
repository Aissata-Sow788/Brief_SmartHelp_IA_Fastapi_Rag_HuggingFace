from pathlib import Path

from app.schemas import TicketResponse
from fastapi import APIRouter, UploadFile, File, Form
from typing import Optional
from fastapi import HTTPException
from app.services.audio_service import AudioDecodeError, transcribe_audio
from app.config import MAX_FILE_SIZE_MB
from app.services.image_service import ImageDecodeError, classify_image
from app.services.rag_service import build_index, get_policy_by_id, search
from app.services.ticket_service import determine_status

router = APIRouter()
DOCUMENTS_PATH = Path(__file__).resolve().parent / "documents" / "faq_cgv.txt"

@router.post("/support-ticket")
async def support_ticket(audio: Optional[UploadFile] = File(None),
                         image: Optional[UploadFile] = File(None),
                         text: Optional[str] = Form(None)):
        # try/except global : toute erreur imprévue renvoie une 500 propre au lieu de planter
        try:
            transcribed_text = None

            #  Audio : validation + transcription ASR (Whisper) 
            if audio is not None:
                    if not audio.content_type or not audio.content_type.startswith("audio/"):
                        raise HTTPException(status_code=400, detail="Le fichier audio n'est pas valide")
                    audio_bytes = await audio.read()
                    if not audio_bytes:
                        raise HTTPException(status_code=400, detail="Le fichier audio est vide")
                    try:
                        transcribed_text = transcribe_audio(audio_bytes)
                    except AudioDecodeError as e:
                        raise HTTPException(status_code=400, detail=str(e))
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
                    except ImageDecodeError as e:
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
            collection = build_index(str(DOCUMENTS_PATH))

            query_parts = [
                value.strip()
                for value in (text, transcribed_text, image_diagnosis_str)
                if value and value.strip()
            ]
            has_visible_damage = (
                image_diagnosis
                and image_diagnosis.get("defaut_detecte")
                and image_diagnosis_str
                and image_diagnosis_str.startswith("Produit cassé ou endommagé visible")
            )
            if has_visible_damage:
                matched_policy = get_policy_by_id(str(DOCUMENTS_PATH), "1.1")
            elif query_parts:
                matched_policy = search(" ".join(query_parts), collection)
 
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