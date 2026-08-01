from pydantic import BaseModel
from enum import Enum
from typing import Optional

class TicketStatus(str, Enum):
    remboursable = "Remboursable"
    a_vérifier = "À vérifier"
    refusé = "Refusé"


class TicketResponse(BaseModel):

    proposed_status: TicketStatus
    transcribed_text: Optional[str] = None
    image_diagnosis: Optional[str] = None
    matched_policy: Optional[str] = None