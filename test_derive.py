from simulateur import simuler_sequence
from controle import controler

for scenario in ["normal", "derive_thermique"]:
    sequence = simuler_sequence(scenario)

    points_nok = [
        point for point in sequence
        if controler(point)[0] == "NOK"
    ]

    temperature_debut = sequence[0]["temperature_C"]
    temperature_fin = sequence[-1]["temperature_C"]

    print(f"\nScénario : {scenario}")
    print(f"Température initiale : {temperature_debut} °C")
    print(f"Température finale : {temperature_fin} °C")
    print(f"Points hors seuils : {len(points_nok)}")
    