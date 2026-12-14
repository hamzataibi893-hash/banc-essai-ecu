from pathlib import Path

import joblib
import pandas as pd

from simulateur import simuler_sequence
from preparer_donnees import extraire_caracteristiques
from analyse_thermique import analyser_echauffement
from controle import controler


DOSSIER = Path(__file__).resolve().parent


def evaluer():
    sauvegarde = joblib.load(
        DOSSIER / "modeles" / "isolation_forest.joblib"
    )

    modele = sauvegarde["modele"]
    colonnes = sauvegarde["caracteristiques"]
    seuil = sauvegarde["seuil"]

    lignes = []

    # Graines distinctes de l’apprentissage et de la calibration.
    for scenario in [
        "normal",
        "surconsommation",
        "derive_thermique",
    ]:
        for graine in range(1000, 1100):
            sequence = simuler_sequence(scenario, graine=graine)

            caracteristiques = pd.DataFrame(
                [extraire_caracteristiques(sequence)]
            )[colonnes]

            score = float(
                -modele.score_samples(caracteristiques)[0]
            )

            alerte_seuils = any(
                controler(point)[0] == "NOK"
                for point in sequence
            )

            alerte_thermique = any(
                point["alerte"]
                for point in analyser_echauffement(sequence)
            )

            lignes.append({
                "scenario": scenario,
                "graine": graine,
                "anomalie_attendue": scenario != "normal",
                "alerte_seuils": alerte_seuils,
                "alerte_thermique": alerte_thermique,
                "alerte_regles_combinees": (
                    alerte_seuils or alerte_thermique
                ),
                "score_ia": score,
                "alerte_ia": score > seuil,
            })

    resultats = pd.DataFrame(lignes)

    print(f"Seuil IA conservé : {seuil:.4f}")
    print("\nAlertes par scénario, sur 100 séquences :")

    resume = resultats.groupby("scenario")[
        [
            "alerte_seuils",
            "alerte_thermique",
            "alerte_regles_combinees",
            "alerte_ia",
        ]
    ].sum()

    print(resume.to_string())

    print("\nComparaison globale :")

    attendu = resultats["anomalie_attendue"]

    for methode in ["alerte_regles_combinees", "alerte_ia"]:
        predit = resultats[methode]

        vrais_positifs = int((attendu & predit).sum())
        faux_positifs = int((~attendu & predit).sum())
        faux_negatifs = int((attendu & ~predit).sum())
        vrais_negatifs = int((~attendu & ~predit).sum())

        rappel = vrais_positifs / (
            vrais_positifs + faux_negatifs
        )

        taux_fausses_alertes = faux_positifs / (
            faux_positifs + vrais_negatifs
        )

        print(f"\n{methode}")
        print(f"Anomalies détectées : {vrais_positifs}/200")
        print(f"Anomalies manquées : {faux_negatifs}/200")
        print(f"Fausses alertes : {faux_positifs}/100")
        print(f"Rappel : {rappel:.1%}")
        print(f"Taux de fausses alertes : {taux_fausses_alertes:.1%}")

    chemin = DOSSIER / "donnees" / "evaluation_ia.csv"
    resultats.to_csv(chemin, index=False)

    print("\nRésultats sauvegardés :", chemin)


if __name__ == "__main__":
    evaluer()
    