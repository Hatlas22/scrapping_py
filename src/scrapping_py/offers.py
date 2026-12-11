import time

import requests

from scrapping_py.config import FILTRES, settings


def recuperer_offres(session: requests.Session) -> list[dict]:
    """Parcourt toutes les pages de l'API et renvoie la liste brute des offres."""
    offres: list[dict] = []
    skip = 0
    total: int | None = None

    while True:
        body = {**FILTRES, "limit": settings.page_size, "skip": skip}
        r = session.post(settings.api_url, json=body, timeout=settings.timeout)
        r.raise_for_status()
        data = r.json()

        resultats = data.get("result", [])
        total = data.get("count", total)
        if not resultats:
            break

        offres.extend(resultats)
        skip += len(resultats)
        print(f"{len(offres)}/{total} offres récupérées")

        if total is not None and skip >= total:
            break
        time.sleep(settings.pause_secondes)

    return offres
