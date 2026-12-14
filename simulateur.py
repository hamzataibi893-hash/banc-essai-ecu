import random


def simuler_mesures(scenario="normal"):
    """Génère une mesure de chaque grandeur."""
    tension = random.uniform(27.5, 28.5)
    courant = random.uniform(1.8, 2.2)
    temperature = random.uniform(25.0, 35.0)

    if scenario == "surconsommation":
        courant = random.uniform(3.5, 4.5)

    return {
        "tension_V": round(tension, 2),
        "courant_A": round(courant, 2),
        "temperature_C": round(temperature, 2),
    }


def simuler_sequence(scenario="normal", graine=42):
    """Génère 61 points représentant 60 secondes simulées."""
    if scenario not in (
        "normal",
        "surconsommation",
        "derive_thermique",
    ):
        raise ValueError("Scénario inconnu.")

    generateur = random.Random(graine)
    sequence = []

    for seconde in range(61):
        if seconde < 5:
            phase = "demarrage"
            courant_base = 2.6
        elif seconde < 15:
            phase = "stabilisation"
            courant_base = 1.9
        else:
            phase = "sous_charge"
            courant_base = 2.4

        tension = 28.0 + generateur.uniform(-0.2, 0.2)
        courant = courant_base + generateur.uniform(-0.1, 0.1)

        temperature = (
            25.0
            + 0.15 * seconde
            + generateur.uniform(-0.2, 0.2)
        )

        # Surconsommation entre 30 et 40 secondes incluses.
        if scenario == "surconsommation" and 30 <= seconde <= 40:
            courant += 1.5

        # Échauffement progressif inhabituel après 20 secondes.
        if scenario == "derive_thermique" and seconde >= 20:
            temperature += 0.5 * (seconde - 20)

        sequence.append({
            "temps_s": seconde,
            "phase": phase,
            "tension_V": round(tension, 2),
            "courant_A": round(courant, 2),
            "temperature_C": round(temperature, 2),
        })

    return sequence