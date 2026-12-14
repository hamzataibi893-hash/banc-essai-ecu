from pathlib import Path

import pandas as pd

from ecu_virtuel import ECUVirtuel


def executer_cycle():
    ecu = ECUVirtuel("ECU-VIRTUEL-001")
    mesures = []

    def relever(phase):
        mesures.append({
            "phase": phase,
            **ecu.statut(),
        })

    def attendre(secondes, phase):
        for _ in range(secondes):
            ecu.avancer(1)
            relever(phase)

    relever("arret_initial")

    ecu.mettre_sous_tension()
    attendre(3, "demarrage")

    ecu.regler_charge(20)
    attendre(30, "charge_20")

    ecu.regler_charge(80)
    attendre(60, "charge_80")

    ecu.couper_alimentation()
    attendre(60, "refroidissement")

    return pd.DataFrame(mesures)


if __name__ == "__main__":
    donnees = executer_cycle()

    dossier = Path(__file__).resolve().parent / "donnees"
    dossier.mkdir(exist_ok=True)

    fichier = dossier / "cycle_ecu_virtuel.csv"
    donnees.to_csv(fichier, index=False)

    print("Cycle terminé.")
    print("Nombre de points :", len(donnees))
    print("Temps final :", donnees["temps_s"].iloc[-1], "s")
    print("Fichier enregistré :", fichier)