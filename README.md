# Banc d’essai pour ECU — ECU Studio

Projet associant supervision, simulation électrique et thermique, analyse et traçabilité des essais de calculateurs électroniques (ECU).

## Périmètre de cette version

Ce dépôt contient le logiciel de simulation et le pilotage d’un ECU virtuel. Les boutons de pilotage agissent sur un modèle logiciel, sans commander de matériel physique.

Une liaison matérielle PC / ESP32 / CAN / ECU a également été réalisée par l’auteur. Son firmware, son câblage détaillé et ses acquisitions ne sont pas inclus dans cette version du dépôt ; la réception CAN réelle n’est donc pas reproductible à partir de ces seuls fichiers.

## Fonctionnement

1. Identifier l’équipement par son numéro de série.
2. Choisir un scénario : normal, surconsommation ou dérive thermique.
3. Générer une séquence de tension, courant et température simulés.
4. Visualiser les courbes, les dépassements des seuils et l’analyse thermique.
5. Enregistrer les essais dans SQLite et exporter les mesures en CSV.

Le mode de pilotage virtuel permet de démarrer et arrêter le modèle, régler sa charge et faire avancer le temps simulé. Les mesures et le journal de commandes peuvent être exportés dans un rapport PDF. Ce mode n’applique pas de verdict automatique de conformité.

Une analyse optionnelle par Isolation Forest recherche des séquences inhabituelles à partir de données synthétiques.

## Architecture matérielle du projet

```text
PC / Python
    ↕ USB
ESP32-WROOM-32 (contrôleur TWAI)
    ↕
Transceiver CAN compatible logique 3,3 V
    ↕ CAN_H / CAN_L
ECU
```

L’interprétation des trames dépend des identifiants CAN et du format propres à l’ECU. La tension et les paramètres du modèle virtuel sont fictifs et ne constituent pas des consignes de câblage ou d’alimentation.

## Installation sous Windows

Utiliser Python 3.11 ou ultérieur dans un environnement virtuel :

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Ouvrir ensuite http://localhost:8501. Les bases locales sont créées au fil des enregistrements.

## Préparer l’analyse IA (facultatif)

Le modèle entraîné n’est pas fourni. Pour le recréer à partir des simulations :

```powershell
.\.venv\Scripts\python.exe preparer_donnees.py
.\.venv\Scripts\python.exe entrainer_ia.py
.\.venv\Scripts\python.exe evaluer_ia.py
```

Sans modèle, les autres fonctions restent utilisables et l’interface signale l’indisponibilité de l’analyse IA.

## Fichiers principaux

| Fichier | Rôle |
| --- | --- |
| `app.py` | Interface de supervision Streamlit |
| `simulateur.py` | Génération des mesures synthétiques |
| `controle.py` | Vérification des seuils |
| `analyse_thermique.py` | Analyse de l’échauffement |
| `diagnostic.py` | Diagnostic des séquences simulées |
| `stockage.py` | Enregistrement SQLite |
| `ecu_virtuel.py` | Modèle électrique et thermique simplifié |
| `pilotage_ecu.py` | Commandes du modèle virtuel |
| `rapport_ecu.py` | Export PDF |

Les résultats OK / NOK correspondent aux seuils du logiciel : ils ne constituent pas une certification d’un ECU réel. Les sessions de pilotage restent en mémoire ; exporter les résultats pour les conserver.

## Vérifications disponibles

```powershell
.\.venv\Scripts\python.exe test_sequence.py
.\.venv\Scripts\python.exe test_echauffement.py
.\.venv\Scripts\python.exe test_derive.py
```

Ces scripts affichent des résultats de simulation ; ils ne remplacent pas une campagne de validation sur matériel.
