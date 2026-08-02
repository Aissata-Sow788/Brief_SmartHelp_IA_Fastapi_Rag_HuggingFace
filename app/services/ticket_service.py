from app.schemas import TicketStatus



def determine_status(matched_policy, image_diagnosis):

    if matched_policy and "Refusé" in matched_policy:
        return TicketStatus.refusé
    elif matched_policy and "Remboursable" in matched_policy and image_diagnosis:
        return TicketStatus.remboursable
    else :
        return TicketStatus.a_vérifier

    