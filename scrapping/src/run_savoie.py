from scraper_core.engine import ScraperEngine
from scraper_core.pg_storage import PostgresWebcamStore
from sources.skaping_savoie import SkapingSavoieSource

#test
def main() -> None:
    store = PostgresWebcamStore()
    try:
        source = SkapingSavoieSource(html_fallback_file=None)
        engine = ScraperEngine(source=source, store=store, delay_seconds=1.0)
        engine.run(export_json_path="savoie_cameras.json")
    finally:
        store.close()


if __name__ == "__main__":
    main()