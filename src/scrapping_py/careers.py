from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "Mozilla/5.0 (scraper personnel)"}
MOTS_CLES = ["career", "carriere", "carrière", "recrut", "emploi", "job", "join us", "rejoignez"]
CHEMINS_TESTES = [
    "/careers", "/carrieres", "/carrières", "/jobs", "/emploi", "/recrutement", "/en/careers"
]
IMAGES = (".png", ".jpg", ".jpeg", ".svg", ".gif", ".webp")

_cache: dict[str, str | None] = {}


def _url_valide(url) -> bool:
    return isinstance(url, str) and url.startswith("http") and "linkedin.com" not in url


def racine_site_ats(url: str) -> str | None:
    """Pour un lien d'annonce sur un ATS, renvoie la racine générale du site carrières."""
    parts = urlparse(url)
    if "myworkdayjobs.com" in parts.netloc:
        segments = []
        for s in (x for x in parts.path.split("/") if x):
            if s == "job":
                break
            segments.append(s)
        return f"{parts.scheme}://{parts.netloc}/" + "/".join(segments)
    if any(mot in parts.netloc for mot in ["jobs", "career", "recrut"]):
        return f"{parts.scheme}://{parts.netloc}"
    return None


def domaine_entreprise(row) -> str | None:
    """Renvoie le site officiel de l'entreprise (racine), en ignorant les logos et LinkedIn."""
    for champ in ("organizationUrlImage", "contactURL"):
        url = row.get(champ)
        if _url_valide(url) and not url.lower().endswith(IMAGES):
            parts = urlparse(url)
            if "myworkdayjobs" in parts.netloc or parts.netloc.startswith(("jobs", "career")):
                continue  # déjà traité par racine_site_ats
            return f"{parts.scheme}://{parts.netloc}"
    return None


def chercher_page_carrieres(site: str) -> str | None:
    """Cherche un lien carrières sur la page d'accueil, puis teste quelques chemins courants."""
    try:
        r = requests.get(site, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")
        for a in soup.find_all("a", href=True):
            texte = (a.get_text(" ", strip=True) + " " + a["href"]).lower()
            if any(mot in texte for mot in MOTS_CLES):
                return urljoin(site, a["href"])
    except requests.RequestException:
        pass

    for chemin in CHEMINS_TESTES:
        try:
            r = requests.head(site.rstrip("/") + chemin, headers=HEADERS,
                              timeout=10, allow_redirects=True)
            if r.status_code < 400:
                return r.url
        except requests.RequestException:
            continue
    return None


def site_carriere_general(row) -> str | None:
    """Renvoie l'URL générale du site carrières d'une entreprise, ou None."""
    url_annonce = row.get("contactURL")
    if _url_valide(url_annonce):
        racine = racine_site_ats(url_annonce)
        if racine:
            return racine

    site = domaine_entreprise(row)
    if not site:
        return None
    if site not in _cache:
        _cache[site] = chercher_page_carrieres(site)
    return _cache[site]