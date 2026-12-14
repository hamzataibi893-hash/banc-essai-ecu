import math
from enum import Enum


class EtatECU(Enum):
    ARRET = "ARRÊT"
    DEMARRAGE = "DÉMARRAGE"
    PRET = "PRÊT"
    DEFAUT = "DÉFAUT"


class ECUVirtuel:
    """Modèle électrique et thermique fictif de démonstration."""

    def __init__(self, numero_serie):
        self.numero_serie = numero_serie
        self.etat = EtatECU.ARRET
        self.temps_demarrage = 0.0
        self.temps_simule = 0.0
        self.motif_defaut = None
        self.charge = 0.0

        # Paramètres fictifs, à adapter à chaque type d'ECU.
        self.tension_nominale = 28.0
        self.temperature_ambiante = 25.0
        self.temperature = self.temperature_ambiante

        # Échauffement à l'équilibre par ampère consommé.
        self.gain_thermique = 8.0

        # Constante de temps : plus elle est grande,
        # plus la température évolue lentement.
        self.constante_thermique = 60.0

    def mettre_sous_tension(self):
        if self.etat != EtatECU.ARRET:
            return "Commande refusée : l’ECU doit être arrêté."

        self.etat = EtatECU.DEMARRAGE
        self.temps_demarrage = 0.0
        self.charge = 0.0

        return "Alimentation activée. Démarrage en cours."

    def courant(self):
        if self.etat == EtatECU.ARRET:
            return 0.0

        if self.etat == EtatECU.DEMARRAGE:
            return 2.6

        # Dans ce modèle, un défaut mémorisé ne coupe pas
        # automatiquement l'alimentation ni la charge.
        return 0.5 + 0.025 * self.charge

    def avancer(self, secondes):
        """Avance le temps simulé sans attente réelle."""
        if not math.isfinite(secondes) or secondes <= 0:
            raise ValueError("La durée doit être positive et finie.")

        restant = float(secondes)

        while restant > 0:
            pas = min(1.0, restant)

            # Respecte exactement la fin du démarrage à 3 s.
            if self.etat == EtatECU.DEMARRAGE:
                pas = min(
                    pas,
                    3.0 - self.temps_demarrage
                )

            temperature_cible = (
                self.temperature_ambiante
                + self.gain_thermique * self.courant()
            )

            # Réponse thermique progressive du premier ordre.
            self.temperature = (
                temperature_cible
                + (self.temperature - temperature_cible)
                * math.exp(-pas / self.constante_thermique)
            )

            self.temps_simule += pas
            restant = max(0.0, restant - pas)

            if self.etat == EtatECU.DEMARRAGE:
                self.temps_demarrage += pas

                if self.temps_demarrage >= 3.0:
                    self.etat = EtatECU.PRET

    def regler_charge(self, pourcentage):
        if self.etat != EtatECU.PRET:
            return "Commande refusée : l’ECU doit être prêt."

        if (
            not math.isfinite(pourcentage)
            or not 0 <= pourcentage <= 100
        ):
            return "Charge refusée : valeur attendue entre 0 et 100 %."

        self.charge = float(pourcentage)
        return f"Charge réglée à {self.charge:.0f} %."

    def injecter_defaut(self, motif):
        if self.etat not in (
            EtatECU.DEMARRAGE,
            EtatECU.PRET,
        ):
            return "Commande refusée : l’ECU n’est pas actif."

        if not motif.strip():
            return "Un motif de défaut est obligatoire."

        self.motif_defaut = motif.strip()
        self.etat = EtatECU.DEFAUT

        return "Défaut injecté."

    def couper_alimentation(self):
        self.etat = EtatECU.ARRET
        self.charge = 0.0
        self.temps_demarrage = 0.0

        # La température ne chute pas instantanément.
        # Le refroidissement se produit lors des appels à avancer().
        return "Alimentation coupée."

    def reinitialiser_defaut(self):
        if self.etat != EtatECU.ARRET:
            return "Réinitialisation refusée : coupe l’alimentation."

        self.motif_defaut = None
        return "Mémoire de défaut réinitialisée."

    def mesures(self):
        return {
            "temps_s": round(self.temps_simule, 2),
            "tension_V": (
                0.0
                if self.etat == EtatECU.ARRET
                else self.tension_nominale
            ),
            "courant_A": round(self.courant(), 2),
            "temperature_C": round(self.temperature, 2),
        }

    def statut(self):
        return {
            "numero_serie": self.numero_serie,
            "etat": self.etat.value,
            "dernier_defaut": self.motif_defaut,
            "charge_pct": self.charge,
            **self.mesures(),
        }


if __name__ == "__main__":
    ecu = ECUVirtuel("ECU-VIRTUEL-001")

    print("\n1. ECU arrêté")
    print(ecu.statut())

    print("\n2. Démarrage")
    print(ecu.mettre_sous_tension())
    ecu.avancer(3)
    print(ecu.statut())

    print("\n3. Fonctionnement à 20 % pendant 30 s")
    print(ecu.regler_charge(20))
    ecu.avancer(30)
    print(ecu.statut())

    print("\n4. Fonctionnement à 80 % pendant 60 s")
    print(ecu.regler_charge(80))
    ecu.avancer(60)
    print(ecu.statut())

    print("\n5. Arrêt et refroidissement pendant 60 s")
    print(ecu.couper_alimentation())
    ecu.avancer(60)
    print(ecu.statut())
    