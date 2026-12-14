from simulateur import simuler_mesures
from controle import controler
from stockage import enregistrer_essai


def lancer_essai():
    numero_serie = input("Numéro de série : ").strip()

    if not numero_serie:
        print("Erreur : le numéro de série est obligatoire.")
        return

    print("\nScénarios disponibles :")
    print("1 - Normal")
    print("2 - Surconsommation")

    choix = input("Choisir 1 ou 2 : ").strip()

    if choix not in ["1", "2"]:
        print("Erreur : choix invalide.")
        return

    scenario = "normal" if choix == "1" else "surconsommation"

    mesures = simuler_mesures(scenario)
    verdict, details = controler(mesures)

    identifiant = enregistrer_essai(
        numero_serie, scenario, mesures, verdict
    )

    print(f"\nEssai enregistré : n° {identifiant}")
    print(f"Équipement : {numero_serie}")
    print(f"Scénario : {scenario}")
    print(f"Verdict global : {verdict}")

    for grandeur, resultat in details.items():
        print(
            f"{grandeur} : {resultat['valeur']} "
            f"| {resultat['verdict']}"
        )


if __name__ == "__main__":
    lancer_essai()