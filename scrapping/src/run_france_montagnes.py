import argparse
import logging
import os

from scraper_core.api_store import ApiWebcamStore, DryRunStore
from scraper_core.carbon import track_emissions
from scraper_core.engine import ScraperEngine
from sources.france_montagnes_savoie import FranceMontagnesSavoieSource

DEFAULT_API_URL = "http://127.0.0.1:8000"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Cherche les webcams France Montagnes situées en Savoie et les propose à l'API."
    )
    parser.add_argument(
        "--api-url",
        default=os.getenv("FASTAPI_URL", DEFAULT_API_URL),
        help="URL du backend FastAPI (défaut : $FASTAPI_URL, sinon %(default)s)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Scrape sans rien envoyer à l'API",
    )
    parser.add_argument(
        "--export",
        default="france_montagnes_savoie_cameras.json",
        help="Fichier JSON où exporter les webcams trouvées (défaut : %(default)s)",
    )
    parser.add_argument(
        "--html",
        help="Lire une liste de stations ou une fiche station depuis un fichier HTML local",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=1.0,
        help="Pause en secondes entre deux pages caméra (défaut : %(default)s)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    store = DryRunStore() if args.dry_run else ApiWebcamStore(args.api_url)
    source = FranceMontagnesSavoieSource(html_fallback_file=args.html)
    engine = ScraperEngine(source=source, store=store, delay_seconds=args.delay)
    with track_emissions():
        engine.run(export_json_path=args.export)


if __name__ == "__main__":
    main()
