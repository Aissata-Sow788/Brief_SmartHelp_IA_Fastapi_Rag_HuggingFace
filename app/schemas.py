from pydantic import BaseModel
from enum import Enum
from typing import Optional


# Enum : liste fermée des statuts possibles pour un ticket.
class TicketStatus(str, Enum):
    remboursable = "Remboursable"
    a_vérifier = "À vérifier"
    refusé = "Refusé"


# TicketResponse la structure exacte de la réponse JSON renvoyée par l'API.
# Pydantic valide automatiquement chaque champ (types, valeurs autorisées),
class TicketResponse(BaseModel):

    # Obligatoire il y a toujours un statut proposé, quel que soit ce que le client a envoyé.
    proposed_status: TicketStatus

    # Optionnel peut être None rempli seulement si un audio a été transcrit.
    transcribed_text: Optional[str] = None

    # Optionnel rempli seulement si une image a été classifiée.
    image_diagnosis: Optional[str] = None

    # Optionnel rempli seulement si une règle CGV/FAQ a été trouvée par le RAG.
    matched_policy: Optional[str] = None