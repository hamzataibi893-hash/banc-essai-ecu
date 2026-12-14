from controle import LIMITES

LIBELLES = {
    "tension_V": ("Tension", "V"),
    "courant_A": ("Courant", "A"),
    "temperature_C": ("Température", "°C"),
}


def diagnostiquer_sequence(sequence):
    episodes = []

    for grandeur, (minimum, maximum) in LIMITES.items():
        libelle, unite = LIBELLES[grandeur]
        episode = None

        for point in sorted(sequence, key=lambda p: p["temps_s"]):
            valeur = point[grandeur]
            temps = point["temps_s"]

            if valeur > maximum:
                sens = "supérieur"
                limite = maximum
            elif valeur < minimum:
                sens = "inférieur"
                limite = minimum
            else:
                sens = None

            # Termine l'épisode au retour à la normale,
            # ou si le type de dépassement change.
            if episode is not None and sens != episode["sens"]:
                episodes.append(episode)
                episode = None

            if sens is not None:
                if episode is None:
                    episode = {
                        "grandeur": libelle,
                        "unite": unite,
                        "sens": sens,
                        "limite": limite,
                        "debut_s": temps,
                        "fin_s": temps,
                        "nombre_points": 1,
                        "extreme": valeur,
                    }
                else:
                    episode["fin_s"] = temps
                    episode["nombre_points"] += 1

                    if sens == "supérieur":
                        episode["extreme"] = max(
                            episode["extreme"], valeur
                        )
                    else:
                        episode["extreme"] = min(
                            episode["extreme"], valeur
                        )

        if episode is not None:
            episodes.append(episode)

    return sorted(episodes, key=lambda e: e["debut_s"])


def formater_diagnostic(episodes):
    if not episodes:
        return "Aucun dépassement des limites actuelles."

    lignes = []

    for episode in episodes:
        intervalle = episode["fin_s"] - episode["debut_s"]

        lignes.append(
            f"{episode['grandeur']} : "
            f"{episode['sens']} à {episode['limite']:g} "
            f"{episode['unite']}, "
            f"de {episode['debut_s']:g} à "
            f"{episode['fin_s']:g} s. "
            f"{episode['nombre_points']} points non conformes ; "
            f"intervalle entre première et dernière mesure : "
            f"{intervalle:g} s. "
            f"Valeur extrême : {episode['extreme']:.2f} "
            f"{episode['unite']}."
        )

    return "\n\n".join(lignes)