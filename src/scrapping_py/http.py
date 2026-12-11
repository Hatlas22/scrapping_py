import requests

from scrapping_py.config import settings


def creer_session() -> requests.Session:
    session = requests.Session()
    session.headers.update({
        "User-Agent": settings.user_agent,
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Origin": settings.site_url,
        "Referer": settings.site_url + "/",
        "X-Api-Key": settings.x_api_key
    })
    return session
