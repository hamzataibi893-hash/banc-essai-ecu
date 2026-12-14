from simulateur import simuler_sequence
from analyse_thermique import analyser_echauffement

for scenario in ["normal", "derive_thermique"]:
    sequence = simuler_sequence(scenario)
    analyses = analyser_echauffement(sequence)

    alertes = [
        analyse for analyse in analyses
        if analyse["alerte"]
    ]

    vitesse_max = max(
        analyse["vitesse_C_s"]
        for analyse in analyses
    )

    print(f"\nScénario : {scenario}")
    print(f"Vitesse maximale : {vitesse_max:.3f} °C/s")
    print(f"Alerte thermique : {'OUI' if alertes else 'NON'}")

    if alertes:
        print(
            "Première alerte à",
            alertes[0]["temps_s"],
            "secondes"
        )
        