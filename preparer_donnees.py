from pathlib import Path

import pandas as pd

from simulateur import simuler_sequence


def extraire_caracteristiques(sequence):
    donnees = pd.DataFrame(sequence)

    temps = donnees["temps_s"].to_numpy()
    temperatures = donnees["temperature_C"].to_numpy()

    # Chaque intervalle de 10 points représente ici 10 secondes.
    vitesses = (
        (temperatures[10:] - temperatures[:-10])
        / (temps[10:] - temps[:-10])
    )

    return {
        "tension_moyenne": donnees["tension_V"].mean(),
        "tension_minimale": donnees["tension_V"].min(),
        "courant_moyen": donnees["courant_A"].mean(),
        "courant_maximal": donnees["courant_A"].max(),
        "temperature_finale": temperatures[-1],
        "vitesse_thermique_max": vitesses.max(),
    }


def creer_donnees():
    dossier = Path(__file__).resolve().parent / "donnees"
    dossier.mkdir(exist_ok=True)

    lignes = []

    for graine in range(200):
        sequence = simuler_sequence("normal", graine=graine)
        caracteristiques = extraire_caracteristiques(sequence)

        lignes.append({
            "graine": graine,
            **caracteristiques,
        })

    donnees = pd.DataFrame(lignes)

    apprentissage = donnees.iloc[:150]
    calibration = donnees.iloc[150:]

    apprentissage.to_csv(
        dossier / "normales_apprentissage.csv",
        index=False
    )

    calibration.to_csv(
        dossier / "normales_calibration.csv",
        index=False
    )

    print("Séquences normales d’apprentissage :", len(apprentissage))
    print("Séquences normales de calibration :", len(calibration))
    print("Fichiers enregistrés dans :", dossier)


if __name__ == "__main__":
    creer_donnees()