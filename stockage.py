import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from controle import controler


BASE = Path(__file__).resolve().parent / "essais.db"


def enregistrer_essai(numero_serie, scenario, mesures, verdict):
    """Enregistre un essai composé d'une mesure par grandeur."""
    with sqlite3.connect(BASE) as connexion:
        connexion.execute("""
            CREATE TABLE IF NOT EXISTS essais (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date_utc TEXT NOT NULL,
                numero_serie TEXT NOT NULL,
                scenario TEXT NOT NULL,
                tension_V REAL NOT NULL,
                courant_A REAL NOT NULL,
                temperature_C REAL NOT NULL,
                verdict TEXT NOT NULL
            )
        """)

        curseur = connexion.execute("""
            INSERT INTO essais (
                date_utc,
                numero_serie,
                scenario,
                tension_V,
                courant_A,
                temperature_C,
                verdict
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            datetime.now(timezone.utc).isoformat(timespec="seconds"),
            numero_serie,
            scenario,
            mesures["tension_V"],
            mesures["courant_A"],
            mesures["temperature_C"],
            verdict,
        ))

        identifiant = curseur.lastrowid

    return identifiant


def enregistrer_sequence(numero_serie, scenario, sequence):
    """Enregistre une séquence complète et son verdict global."""
    numero_serie = numero_serie.strip()

    if not numero_serie:
        raise ValueError("Le numéro de série est obligatoire.")

    if not sequence:
        raise ValueError("La séquence est vide.")

    verdicts = [
        controler(point)[0]
        for point in sequence
    ]

    verdict_global = "NOK" if "NOK" in verdicts else "OK"

    with sqlite3.connect(BASE) as connexion:
        connexion.execute("PRAGMA foreign_keys = ON")

        connexion.execute("""
            CREATE TABLE IF NOT EXISTS essais_sequences (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date_utc TEXT NOT NULL,
                numero_serie TEXT NOT NULL,
                scenario TEXT NOT NULL,
                verdict TEXT NOT NULL,
                nombre_points INTEGER NOT NULL
            )
        """)

        connexion.execute("""
            CREATE TABLE IF NOT EXISTS mesures_sequences (
                essai_id INTEGER NOT NULL,
                temps_s REAL NOT NULL,
                phase TEXT NOT NULL,
                tension_V REAL NOT NULL,
                courant_A REAL NOT NULL,
                temperature_C REAL NOT NULL,
                PRIMARY KEY (essai_id, temps_s),
                FOREIGN KEY (essai_id)
                    REFERENCES essais_sequences(id)
            )
        """)

        curseur = connexion.execute("""
            INSERT INTO essais_sequences (
                date_utc,
                numero_serie,
                scenario,
                verdict,
                nombre_points
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            datetime.now(timezone.utc).isoformat(timespec="seconds"),
            numero_serie,
            scenario,
            verdict_global,
            len(sequence),
        ))

        essai_id = curseur.lastrowid

        connexion.executemany("""
            INSERT INTO mesures_sequences (
                essai_id,
                temps_s,
                phase,
                tension_V,
                courant_A,
                temperature_C
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, [
            (
                essai_id,
                point["temps_s"],
                point["phase"],
                point["tension_V"],
                point["courant_A"],
                point["temperature_C"],
            )
            for point in sequence
        ])

    return essai_id, verdict_global