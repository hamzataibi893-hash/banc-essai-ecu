from simulateur import simuler_sequence
from controle import controler

for scenario in ["normal", "surconsommation"]:
    sequence = simuler_sequence(scenario)

    points_nok = [
        point
        for point in sequence
        if controler(point)[0] == "NOK"
    ]

    print(f"\nScénario : {scenario}")
    print(f"Nombre de mesures : {len(sequence)}")
    print(f"Points NOK : {len(points_nok)}")

    if points_nok:
        print(
            "Premier point NOK :",
            points_nok[0]["temps_s"],
            "secondes"
        )
        