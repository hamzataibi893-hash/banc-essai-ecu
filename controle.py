from simulateur import simuler_mesures

# Seuils fictifs de démonstration, sans valeur de norme avionique.
LIMITES = {
    "tension_V": (27.0, 29.0),
    "courant_A": (1.5, 3.0),
    "temperature_C": (20.0, 60.0),
}


def controler(mesures):
    details = {}

    for grandeur, (minimum, maximum) in LIMITES.items():
        valeur = mesures[grandeur]
        conforme = minimum <= valeur <= maximum

        details[grandeur] = {
            "valeur": valeur,
            "minimum": minimum,
            "maximum": maximum,
            "verdict": "OK" if conforme else "NOK",
        }

    verdict_global = (
        "OK"
        if all(d["verdict"] == "OK" for d in details.values())
        else "NOK"
    )

    return verdict_global, details


if __name__ == "__main__":
    for scenario in ["normal", "surconsommation"]:
        mesures = simuler_mesures(scenario)
        verdict, details = controler(mesures)

        print(f"\nScénario : {scenario}")
        print(f"Verdict global : {verdict}")

        for grandeur, resultat in details.items():
            print(
                f"  {grandeur} : {resultat['valeur']} "
                f"| limites [{resultat['minimum']}, "
                f"{resultat['maximum']}] "
                f"| {resultat['verdict']}"
            )