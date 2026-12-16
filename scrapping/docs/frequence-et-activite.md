# Fréquence, nature et activité des webcams scrapées

Ce document explique comment le scraper détermine, pour chaque webcam, ce
qu'elle publie, si elle publie encore, et à quelle fréquence, ainsi que les
choix faits en chemin. Les exemples viennent de Skaping, la première source.

## Ce qui est stocké

Trois colonnes de la table `Webcam` (migration Alembic
`0003_webcam_media_activity`) :

| Colonne          | Valeurs                                    | Sens                                                      |
| ---------------- | ------------------------------------------ | --------------------------------------------------------- |
| `mediaType`      | `IMAGE`, `VIDEO`, `LIVE`                   | photos à intervalle fixe, courtes vidéos, direct continu  |
| `activityStatus` | `ACTIVE`, `SUSPECTED_INACTIVE`, `INACTIVE` | dernier média de moins d'1 jour, de 1 à 10 jours, au-delà |
| `refreshMinutes` | entier > 0, ou vide                        | intervalle entre deux médias, en minutes                  |

Les trois peuvent être vides : elles sont inconnues pour les webcams ajoutées à
la main par le formulaire.

**Pourquoi des minutes ?** Les webcams scrapées publient toutes les 5 à 60
minutes : la seconde n'apporte rien et rend les valeurs moins lisibles.
L'ancienne colonne `refreshSeconds` a été renommée, et ses valeurs converties
(arrondies à la minute, 1 minute au minimum).

**Pourquoi vide pour un direct ?** Un flux continu n'a pas d'intervalle : 0 ou
1 minute serait faux, et l'API refuse 0.

## Nature de la webcam (`mediaType`)

Chaque page caméra Skaping contient la configuration de son lecteur, avec un
champ `"mediaTypes"` : `image`, `video` ou `frame` (direct). Le scraper le lit
dans la page qu'il télécharge déjà : aucune requête en plus. Si plusieurs types
sont listés, `image` l'emporte, puis `video`.

## Activité (`activityStatus`)

On regarde l'âge du dernier média publié :

- moins d'1 jour : `ACTIVE` ;
- de 1 à 10 jours : `SUSPECTED_INACTIVE` (peut-être une panne passagère) ;
- plus de 10 jours : `INACTIVE`.

Pour les photos et vidéos, la date du dernier média est dans l'URL de la
dernière image (balise `og:image` de la page). Pour un direct, c'est l'en-tête
HTTP `Last-Modified` de sa vignette.

Le statut est calculé au moment du scraping : il faut relancer le scraper
régulièrement pour qu'il reste juste.

## Fréquence (`refreshMinutes`)

### Ce que Skaping expose

Skaping n'affiche la fréquence nulle part. En revanche, ses images sont
publiques et nommées par date et heure de Paris :

```text
https://skaping.s3.gra.io.cloud.ovh.net/grand-lac/grand-port/2026/12/16/large/12-00.jpg
                                                             AAAA/MM/JJ        HH-MM
```

(Les vidéos ont la même forme, sans `large/`.) Une image qui n'existe pas
renvoie une erreur 403. On peut donc tester si une webcam a publié à une minute
donnée avec une simple requête `HEAD`, sans télécharger l'image.

### Méthode

1. Partir de la dernière image (`og:image`).
2. Remonter minute par minute jusqu'à trouver l'image précédente : le premier
   écart est mesuré.
3. Mesurer un 2e écart, en testant d'abord autour du premier (± 2 minutes),
   puis minute par minute si rien n'y est.
4. Si les deux écarts concordent (à 2 minutes près), la fréquence est leur
   moyenne. Sinon, mesurer un 3e écart : la fréquence est celle de deux écarts
   qui concordent, s'il y en a.
5. Sinon, la fréquence reste vide.

### Choix et paramètres

| Choix                                       | Pourquoi                                                                                                                     |
| ------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| Au moins **2 écarts qui concordent**        | Un seul écart ne prouve pas que la fréquence est constante (image manquante, webcam arrêtée la nuit).                        |
| **3e écart** si les deux premiers diffèrent | Une image manquante donne un écart double (10, 30, 10) : le 3e départage.                                                    |
| Tolérance de **2 minutes**                  | Certaines webcams publient avec une minute de décalage (12:01, 11:51, 11:40).                                                |
| Recherche limitée à **2 heures**            | Au-delà, la webcam était arrêtée (nuit, panne) : ce n'est pas sa fréquence.                                                  |
| Recherche **minute par minute**             | Les heures ne tombent pas toujours sur des multiples de 5 : on trouve ainsi l'image la plus proche, sans supposer de grille. |
| 2e écart cherché **autour du 1er**          | Quand la fréquence est constante, 1 à 3 requêtes suffisent au lieu de 10 à 60.                                               |
| **0,1 s** entre deux requêtes `HEAD`        | Ménager le serveur de Skaping.                                                                                               |
| Heure de **Paris** (`tzdata`)               | Les noms de fichiers sont en heure locale ; Windows n'a pas les fuseaux horaires sans ce paquet.                             |

Coût : environ 15 à 70 requêtes `HEAD` par webcam selon sa fréquence ; un
passage complet sur la Savoie prend quelques minutes.

Les écarts mesurés et la date du dernier média sont gardés dans l'export JSON
(`refresh_intervals`, `last_media_at`) pour pouvoir vérifier chaque valeur.

### Pistes écartées

- **L'API interne de Skaping** (`api.skaping.com/media/search`) donne la liste
  des images d'une journée en une requête. Elle utilise une clé propre à
  chaque caméra, écrite dans la page, et n'est pas prévue pour des tiers. Elle
  n'est pas utilisée tant que l'équipe (ou Skaping) n'a pas validé son usage.
- **Observer la dernière image à plusieurs passages du scraper** : fiable mais
  lent (plusieurs passages nécessaires) et imprécis selon l'heure des passages.

## Mise à jour des webcams déjà en base

L'API refuse les doublons (`POST /api/v1/webcams` répond 409) et indique alors
la webcam existante : son `id` et son `url`. Elle compare d'abord l'URL, puis le
nom. L'URL est normalisée avant d'être comparée et enregistrée : schéma et domaine
en minuscules, sans port par défaut ni `/` final. `http` et `https` désignent la
même webcam, mais le schéma envoyé est conservé, car certaines webcams ne sont
servies qu'en `http`. Le scraper :

- si c'est la même caméra (même URL) : met à jour la fréquence, la nature et
  l'activité avec `PATCH /api/v1/webcams/{id}` ;
- si c'est une autre caméra qui porte le même nom : n'y touche pas.

`PATCH` ne modifie que ces trois champs : le nom, la position, l'URL et le
statut d'intégration ne peuvent pas être changés par cette route. Une valeur
qui n'a pas pu être mesurée n'est pas envoyée, pour ne pas effacer une mesure
précédente ; seul un direct efface explicitement sa fréquence.

## Premier passage (Savoie, 16 décembre 2026)

Sur les 89 webcams Skaping de Savoie :

- **Nature** : 83 `IMAGE`, 5 `VIDEO`, 1 `LIVE`.
- **Activité** : 85 `ACTIVE`, 4 `INACTIVE` (la plus ancienne n'a rien publié
  depuis janvier 2022).
- **Fréquence** : 10 min (39), 30 min (32), 20 min (9), 5 min (3), 15 min (2),
  60 min (2), aucune (2 : le direct, et une webcam aux écarts irréguliers de 34
  et 42 minutes).

Les valeurs vérifiées à la main sur trois webcams (30, 10 et 15 minutes) sont
retrouvées par le scraper.

## Ajouter une source

Le calcul ne dépend d'aucun site (`src/scraper_core/media_timing.py`). Une
nouvelle source doit fournir :

- la date de son dernier média ;
- une fonction `exists(date)` qui dit si un média a été publié à cette minute.

Elle appelle ensuite `measure_intervals`, `refresh_minutes_from` et
`activity_status`. Si le site indique directement sa fréquence, il suffit de la
convertir en minutes.
