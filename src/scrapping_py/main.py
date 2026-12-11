import sys
import time

import requests

from scrapping_py import state
from scrapping_py.careers import site_carriere_general
from scrapping_py.config import settings
from scrapping_py.http import creer_session
from scrapping_py.notify import ecrire_rapport, envoyer_email
from scrapping_py.offers import recuperer_offres
from scrapping_py.pages import generer_pages


def main() -> None:
    try:
        offres = recuperer_offres(creer_session())
    except requests.RequestException as e:
        # Code de sortie non nul : GitHub Actions marque l'exécution en échec
        print(f"Échec de la récupération des offres : {e}")
        sys.exit(1)

    offres_uniques = list({o["id"]: o for o in offres}.values())

    conn = state.ouvrir()
    try:
        premiere_fois = state.est_vide(conn)
        nouvelles = state.enregistrer_offres(conn, offres_uniques)

        entreprises: dict[str, dict] = {}
        for o in offres_uniques:
            entreprises.setdefault(o["organizationName"], o)

        for nom, offre in entreprises.items():
            if not state.entreprise_connue(conn, nom):
                site = site_carriere_general(offre)
                state.enregistrer_site(conn, nom, site)
                print(f"{nom} -> {site}")
                time.sleep(settings.pause_secondes)

        generer_pages(conn)
    finally:
        conn.close()

    if premiere_fois:
        print(f"Première exécution : {len(offres_uniques)} offres enregistrées, pas d'alerte.")
    elif nouvelles:
        rapport = ecrire_rapport(nouvelles)
        print(f"{len(nouvelles)} nouvelle(s) offre(s). Rapport : {rapport}")
        envoyer_email(
            f"{len(nouvelles)} nouvelle(s) offre(s) VIE",
            rapport.read_text(encoding="utf-8"),
        )
    else:
        print("Aucune nouvelle offre aujourd'hui.")


if __name__ == "__main__":
    main()
