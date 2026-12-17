# Scraper de webcams

Cherche des webcams publiques sur des sites tiers et les propose au backend
(`POST /api/v1/webcams`). Les sources actuelles ciblent la **Savoie (73)** :
**Skaping** et **France Montagnes**.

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
npm run scrapping:install           # uv sync : crée .venv et installe les dépendances
npm run scrapping:skaping           # scrape Skaping et envoie au backend ($FASTAPI_URL, sinon http://127.0.0.1:8000)
npm run scrapping:france-montagnes  # scrape France Montagnes et envoie au backend
npm run scrapping:savoie            # lance les deux scrapers Savoie (Skaping puis France Montagnes)
npm run scrapping:test              # pytest, sans réseau
```

Ou depuis ce dossier :

```sh
uv sync
uv run python src/run_skaping.py --dry-run            # scrape Skaping sans rien envoyer
uv run python src/run_france_montagnes.py --dry-run   # scrape France Montagnes sans rien envoyer
uv run python src/run_skaping.py --api-url http://127.0.0.1:8000
uv run python src/run_skaping.py --help               # toutes les options
uv run pytest
```

Le suivi CodeCarbon est activé par défaut. Chaque exécution écrit son rapport
CSV et, avec les identifiants configurés, envoie ses mesures au dashboard
CodeCarbon avec `OutputMethod.API`.
Configure les identifiants CodeCarbon dans `~/.codecarbon.config` avec
`codecarbon login` / `codecarbon config`, ou exporte `CODECARBON_API_KEY` et
`CODECARBON_EXPERIMENT_ID` dans l'environnement avant de lancer le scraper.
Ne partage pas et ne commit pas la clé API. Pour désactiver le suivi
ponctuellement, définis `CODECARBON_ENABLED=false` :

Pour rejoindre le même projet CodeCarbon que le backend, utilise ton propre
compte et ta propre clé API, mais configure le même `experiment_id` que celui
fourni par le mainteneur du dépôt. Voir la section [CodeCarbon du README
backend](../backend/README.md#backend-carbon-tracking) pour les étapes détaillées.

```sh
CODECARBON_ENABLED=false npm run scrapping:savoie
```

Le rapport est ajouté à `scrapping/emissions/scraper_emissions.csv`. CodeCarbon mesure la machine pendant l'exécution, pas uniquement le processus du scraper : évitez donc de lancer en même temps le suivi CodeCarbon du backend sur la même machine afin de ne pas compter deux fois une partie de la consommation.
Si les fichiers de rapport n'existent pas encore, `npm run emissions:init`
depuis la racine du dépôt crée leurs en-têtes sans écrire de mesures.

Les webcams trouvées sont aussi exportées dans `skaping_savoie_cameras.json` ou
`france_montagnes_savoie_cameras.json` (ignorés par git).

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
4. Détermine la nature, l'activité et la fréquence de la webcam (voir
   ci-dessous).
5. Envoie chaque webcam au backend. Si elle y est déjà (même URL), met à jour
   sa nature, son activité et sa fréquence avec `PATCH`, sans toucher au reste.

Le scraper s'annonce avec son propre User-Agent, qui renvoie vers ce dépôt.
Le `robots.txt` de Skaping autorise les pages caméra.

### Nature, activité et fréquence (Skaping uniquement pour l'instant)

- **Nature** (`mediaType`) : lue dans la configuration du lecteur Skaping
  (`"mediaTypes"`) : `IMAGE` (photos), `VIDEO` (courtes vidéos) ou `LIVE`
  (direct continu).
- **Activité** (`activityStatus`) : selon l'âge du dernier média, `ACTIVE`
  (moins d'1 jour), `SUSPECTED_INACTIVE` (1 à 10 jours) ou `INACTIVE`
  (plus de 10 jours). Pour un direct, c'est l'en-tête `Last-Modified` de
  sa vignette.
- **Fréquence** (`refreshMinutes`) : les images Skaping sont publiques et
  nommées par date et heure de Paris (`…/AAAA/MM/JJ/large/HH-MM.jpg`). En
  partant de la dernière (`og:image`), le scraper remonte minute par minute
  par des requêtes HEAD jusqu'à l'image précédente, puis mesure un 2e écart
  (et un 3e s'ils ne concordent pas). La fréquence n'est retenue que si deux
  écarts concordent à 2 minutes près, et reste vide pour un direct ou si aucune
  image n'est trouvée dans les 2 heures. Les écarts mesurés sont exportés dans
  `refresh_intervals`.

Les choix faits (seuils, tolérance, pistes écartées) sont détaillés dans
[docs/frequence-et-activite.md](docs/frequence-et-activite.md).

### France Montagnes (`france_montagnes_savoie.py`)

1. Parcourt les pages de <https://www.france-montagnes.com/les-stations-en-savoie-fr/>
   pour collecter toutes les fiches stations (`/sit/...`).
2. Lit sur chaque fiche les coordonnées de la station (`data-lat` / `data-lng`)
   et les liens du bloc `#section-webcams`, en dédupliquant les URLs identiques.
3. Confirme le département Savoie (73) via `geo.api.gouv.fr` (avec cache par
   station).
4. Vérifie chaque page ou image webcam et en extrait titre, altitude éventuelle,
   angle de vue (360° pour Roundshot / Neos360) et aperçu, puis envoie les
   webcams accessibles au backend.

Le `robots.txt` de France Montagnes autorise l'ensemble des pages publiques.

## Structure

```text
scrapping/
├── pyproject.toml / uv.lock             # dépendances (uv)
├── src/
│   ├── run_skaping.py                   # point d'entrée Skaping
│   ├── run_france_montagnes.py          # point d'entrée France Montagnes
│   ├── scraper_core/
│   │   ├── engine.py                    # orchestration : découverte, filtre, envoi
│   │   ├── geo.py                       # filtre géographique Savoie (73)
│   │   ├── models.py                    # ScrapedItem
│   │   ├── media_timing.py              # fréquence et activité, quelle que soit la source
│   │   └── api_store.py                 # envoi au backend (et mode dry run)
│   └── sources/
│       ├── base.py                      # interface des sources
│       ├── skaping_savoie.py            # Skaping, filtré sur la Savoie
│       └── france_montagnes_savoie.py   # France Montagnes, filtré sur la Savoie
└── tests/
```

## Ajouter une source

Créer une classe qui hérite de `BaseWebSource` dans `src/sources/` et
implémente `discover_candidates`, `accepts` et `build_item`, puis un point
d'entrée sur le modèle de `run_skaping.py`.
