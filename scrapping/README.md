# Scraper de webcams

Cherche des webcams publiques sur des sites tiers et les propose au backend
(`POST /api/v1/webcams`). La première source est **Skaping**, filtrée sur la
**Savoie (73)**.

Le scraper n'écrit jamais directement en base : il passe par l'API, qui valide
les données et crée chaque webcam en `COMMUNAUTAIRE` / `EVALUATION`. Elle reste
donc à valider par un humain, et une webcam déjà connue (même nom ou même URL)
est refusée avec un 409 : on peut relancer le scraper sans risque.

## Prérequis

- [uv](https://docs.astral.sh/uv/getting-started/installation/) (comme pour le backend)
- Le backend lancé, avec les statuts d'intégration en base (`npm run backend:seed`)

## Utilisation

Depuis la racine du dépôt :

```sh
npm run scrapping:install      # uv sync : crée .venv et installe les dépendances
npm run scrapping:savoie       # scrape et envoie au backend ($FASTAPI_URL, sinon http://127.0.0.1:8000)
npm run scrapping:test         # pytest, sans réseau
```

Ou depuis ce dossier :

```sh
uv sync
uv run python src/run_savoie.py --dry-run          # scrape sans rien envoyer
uv run python src/run_savoie.py --api-url http://127.0.0.1:8000
uv run python src/run_savoie.py --help             # toutes les options
uv run pytest
```

Les webcams trouvées sont aussi exportées dans `savoie_cameras.json`
(ignoré par git).

## Fonctionnement

1. Lit la carte <https://www.skaping.com/camera/map> et associe chaque marqueur
   (coordonnées) à l'URL de sa caméra. Une même caméra publiée sous plusieurs
   URLs (vue `/video`, `/photo`, version traduite...) n'est gardée qu'une fois.
2. Garde les points situés en Savoie : un rectangle englobant élimine d'abord,
   sans réseau, les points lointains, puis
   [geo.api.gouv.fr](https://geo.api.gouv.fr/decoupage-administratif/communes)
   donne la commune et son département.
3. Ouvre la page de chaque caméra (une par seconde) pour lire son titre et sa
   description. Les pages inaccessibles ne sont pas envoyées.
4. Envoie chaque webcam au backend.

Le scraper s'annonce avec son propre User-Agent, qui renvoie vers ce dépôt.
Le `robots.txt` de Skaping autorise les pages caméra.

## Structure

```text
scrapping/
├── pyproject.toml / uv.lock       # dépendances (uv)
├── src/
│   ├── run_savoie.py              # point d'entrée (options en ligne de commande)
│   ├── scraper_core/
│   │   ├── engine.py              # orchestration : découverte, filtre, envoi
│   │   ├── models.py              # ScrapedItem
│   │   └── api_store.py           # envoi au backend (et mode dry run)
│   └── sources/
│       ├── base.py                # interface des sources
│       └── skaping_savoie.py      # Skaping, filtré sur la Savoie
└── tests/
```

## Ajouter une source

Créer une classe qui hérite de `BaseWebSource` dans `src/sources/` et
implémente `discover_candidates`, `accepts` et `build_item`, puis un point
d'entrée sur le modèle de `run_savoie.py`.
