import os

import requests

from scrapping_py.config import settings


def creer_session() -> requests.Session:
    key = os.environ.get("X_API_KEY")
    if not key:
        raise RuntimeError("La variable d'environnement X_API_KEY est absente.")
    session = requests.Session()
    session.headers.update({
        "User-Agent": settings.user_agent,
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Origin": settings.site_url,
        "Referer": settings.site_url + "/",
        "X-Api-Key": key,
    })
    return session
