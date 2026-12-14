from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest


DOSSIER = Path(__file__).resolve().parent

CARACTERISTIQUES = [
    "tension_moyenne",
    "tension_minimale",
    "courant_moyen",
    "courant_maximal",
    "temperature_finale",
    "vitesse_thermique_max",
]


def entrainer():
    apprentissage = pd.read_csv(
        DOSSIER / "donnees" / "normales_apprentissage.csv"
    )

    calibration = pd.read_csv(
        DOSSIER / "donnees" / "normales_calibration.csv"
    )

    modele = IsolationForest(
        n_estimators=200,
        max_samples="auto",
        contamination="auto",
        random_state=42,
        n_jobs=-1,
    )

    # La graine identifie les simulations :
    # elle n'est pas une caractéristique d'apprentissage.
    modele.fit(apprentissage[CARACTERISTIQUES])

    # Plus ce score est grand, plus la séquence est inhabituelle.
    scores_calibration = -modele.score_samples(
        calibration[CARACTERISTIQUES]
    )

    # Seuil expérimental fondé sur les séquences normales.
    seuil = float(np.quantile(scores_calibration, 0.95))

    alertes = scores_calibration > seuil

    dossier_modeles = DOSSIER / "modeles"
    dossier_modeles.mkdir(exist_ok=True)

    chemin = dossier_modeles / "isolation_forest.joblib"

    joblib.dump(
        {
            "modele": modele,
            "caracteristiques": CARACTERISTIQUES,
            "seuil": seuil,
            "quantile_calibration": 0.95,
            "nombre_apprentissage": len(apprentissage),
            "nombre_calibration": len(calibration),
        },
        chemin
    )

    print("Entraînement terminé.")
    print("Séquences d’apprentissage :", len(apprentissage))
    print("Séquences de calibration :", len(calibration))
    print(f"Seuil d’anomalie : {seuil:.4f}")
    print(
        "Alertes sur les normales de calibration : "
        f"{alertes.sum()}/{len(calibration)}"
    )
    print("Modèle sauvegardé :", chemin)


if __name__ == "__main__":
    entrainer()
    