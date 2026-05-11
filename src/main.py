import sys
from loguru import logger

from src.config import settings
from src.maximo.client import MaximoClient
from src.amfg.client import AmfgClient
from src.sync.handler import SyncHandler
from src.state import StateStore


def main():
    logger.remove()
    logger.add(sys.stdout, level=settings.log_level)

    logger.info(
        f"Starting Maximo → AMFG sync | env={settings.environment} dry_run={settings.dry_run}"
    )
    if settings.dry_run:
        logger.warning("DRY RUN enabled — data will be extracted and parsed but NOT sent to AMFG")

    state   = StateStore(settings.state_db_path)
    maximo  = MaximoClient()
    amfg    = AmfgClient()
    handler = SyncHandler(maximo, amfg)

    last_sync = state.get_last_sync()
    if last_sync:
        logger.info(f"Fetching changes since last sync: {last_sync}")
    else:
        logger.info("No previous sync found — fetching all records")

    try:
        pushed = handler.run(since=last_sync)
        if not settings.dry_run:
            ts = state.set_last_sync()
            logger.info(f"Sync complete — {pushed} item(s) pushed | next run will fetch since {ts}")
        else:
            logger.info("Dry run complete — state not updated")
    except Exception as exc:
        logger.error(f"Sync failed: {exc}")
        raise SystemExit(1)
    finally:
        maximo.close()
        amfg.close()


if __name__ == "__main__":
    main()
