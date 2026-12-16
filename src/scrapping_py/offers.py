import time

import requests
from bs4 import BeautifulSoup

from scrapping_py.config import FILTRES, settings

# Champs de l'API contenant la description d'une offre, par ordre de priorité.
CHAMPS_DESCRIPTION = ("missionDescription", "missionProfile")


def _nettoyer_texte(texte: str) -> str:
    """Retire d'éventuelles balises HTML et aplati les espaces superflus."""
    if not texte:
        return ""
    sans_balises = BeautifulSoup(texte, "html.parser").get_text(" ")
    return " ".join(sans_balises.split())


def extraire_description(offre: dict) -> str | None:
    """Fusionne les champs descriptifs d'une offre (missionDescription, missionProfile).

    Renvoie None si aucun contenu exploitable n'est présent.
    """
    morceaux = []
    for champ in CHAMPS_DESCRIPTION:
        brut = offre.get(champ)
        if isinstance(brut, str):
            propre = _nettoyer_texte(brut)
            if propre:
                morceaux.append(propre)
    return " ".join(morceaux) if morceaux else None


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
