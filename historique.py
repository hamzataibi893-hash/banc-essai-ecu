import sqlite3
from stockage import BASE


def afficher_historique(numero_serie):
    if not BASE.exists():
        print("Aucune base de données trouvée.")
        return

    with sqlite3.connect(BASE) as connexion:
        essais = connexion.execute("""
            SELECT id, date_utc, scenario,
                   tension_V, courant_A, temperature_C, verdict
            FROM essais
            WHERE numero_serie = ?
            ORDER BY id
        """, (numero_serie,)).fetchall()

    if not essais:
        print("Aucun essai trouvé pour cet équipement.")
        return

    print(f"\nHistorique de {numero_serie}")

    for essai in essais:
        identifiant, date, scenario, tension, courant, temperature, verdict = essai

        print(f"\nEssai n° {identifiant} | {date}")
        print(f"Scénario : {scenario}")
        print(
            f"Tension : {tension} V | "
            f"Courant : {courant} A | "
            f"Température : {temperature} °C"
        )
        print(f"Verdict : {verdict}")


if __name__ == "__main__":
    numero = input("Numéro de série à rechercher : ").strip()
    afficher_historique(numero)
    