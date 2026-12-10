# Scraper Webcams Savoie

Script de collecte et de synchronisation des webcams de Savoie (73) depuis Skaping vers la base PostgreSQL du projet.

## Prérequis

- Python 3.11+
- Base PostgreSQL configurée avec les tables `"Webcam"` et `"IntegrationStatus"`
- Fichier `.env` à la racine du projet parent contenant `DATABASE_URL` :

```env
DATABASE_URL="postgresql://user:password@localhost:5432/nom_de_la_base"
```

## Installation

Depuis le dossier `scrapping` :

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Si PowerShell bloque l'activation du venv :

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

## Utilisation

Activer l'environnement virtuel puis lancer le scraper depuis `scrapping/src` :

```powershell
.\.venv\Scripts\Activate.ps1
cd src
python run_savoie.py
```

Le script :

1. Récupère les candidats depuis la carte Skaping.
2. Filtre les webcams situées en Savoie (polygone géographique + liste des communes/stations).
3. Vérifie l'accessibilité de chaque caméra et extrait ses métadonnées.
4. Insère ou met à jour les entrées dans PostgreSQL (`"Webcam"`) et exporte un aperçu dans `savoie_cameras.json`.

## Structure

```text
scrapping/
├── .venv/
├── requirements.txt
└── src/
    ├── run_savoie.py              # Point d'entrée
    ├── scraper_core/
    │   ├── engine.py              # Orchestration du scraping
    │   ├── models.py              # Modèle de données ScrapedItem
    │   └── pg_storage.py          # Persistance PostgreSQL
    └── sources/
        ├── base.py                # Interface des sources
        └── skaping_savoie.py      # Adaptateur et filtre Savoie pour Skaping
```
