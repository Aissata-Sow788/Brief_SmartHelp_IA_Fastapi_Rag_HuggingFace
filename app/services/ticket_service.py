from app.schemas import TicketStatus


# Décide du statut final du ticket à partir de la règle CGV trouvée (RAG)
# et de la présence d'un diagnostic image confirmant un défaut réel.
def determine_status(matched_policy, image_diagnosis):

    # Le "matched_policy and ..." évite une erreur si matched_policy vaut None
    # (Python n'évalue pas "in matched_policy" si la première condition est déjà fausse)
    if matched_policy and "Refusé" in matched_policy:
        return TicketStatus.refusé

    # on ne rembourse pas un dommage sans preuve visuelle réelle :
    # image_diagnosis est un dict dès qu'une image est fournie (même produit en bon état),
    # donc on vérifie la clé 'defaut_detecte' plutôt que la simple présence du dict
    elif (
        matched_policy
        and "Remboursable" in matched_policy
        and image_diagnosis
        and image_diagnosis.get("defaut_detecte")
    ):
        return TicketStatus.remboursable

    else:
        return TicketStatus.a_vérifier