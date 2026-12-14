def analyser_echauffement(sequence, fenetre_s=10, seuil=0.4):
    """
    Recherche une hausse de température trop rapide.
    Seuil fictif de démonstration, exprimé en °C/s.
    """
    if fenetre_s <= 0:
        raise ValueError("La fenêtre doit être positive.")

    points = sorted(sequence, key=lambda p: p["temps_s"])
    resultats = []

    for i, point in enumerate(points):
        # Recherche le point précédent le plus proche
        # situé au moins fenetre_s secondes avant.
        precedent = None

        for candidat in reversed(points[:i]):
            if point["temps_s"] - candidat["temps_s"] >= fenetre_s:
                precedent = candidat
                break

        if precedent is None:
            continue

        duree = point["temps_s"] - precedent["temps_s"]

        vitesse = (
            point["temperature_C"]
            - precedent["temperature_C"]
        ) / duree

        resultats.append({
            "temps_s": point["temps_s"],
            "vitesse_C_s": vitesse,
            "alerte": vitesse > seuil,
        })

    return resultats
