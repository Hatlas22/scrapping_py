import sqlite3
from datetime import date

import pytest

from scrapping_py import state


@pytest.fixture
def conn(tmp_path):
    connexion = state.ouvrir(tmp_path / "state.db")
    yield connexion
    connexion.close()


def offre(id_: int = 1, **surcharge):
    """Construit une offre brute au format de l'API Mon VIE Via."""
    donnees = {
        "id": id_,
        "organizationName": "ACME",
        "missionTitle": "Développeur",
        "countryNameEn": "SPAIN",
        "reference": f"VIE{id_}",
        "contactURL": "https://acme.com/careers",
        "missionDescription": "Une mission excitante",
        "missionProfile": "Profil ingénieur",
    }
    donnees.update(surcharge)
    return donnees


def test_ouvrir_cree_le_schema_avec_description(conn):
    colonnes = {ligne[1] for ligne in conn.execute("PRAGMA table_info(offres)")}
    assert "description" in colonnes


def test_est_vide(conn):
    assert state.est_vide(conn)
    state.enregistrer_offres(conn, [offre()])
    assert not state.est_vide(conn)


def test_enregistrer_offres_ne_renvoie_que_les_nouvelles(conn):
    nouvelles = state.enregistrer_offres(conn, [offre(1), offre(2)])
    assert [o["id"] for o in nouvelles] == [1, 2]

    # Les offres déjà connues ne sont pas renvoyées
    assert state.enregistrer_offres(conn, [offre(1), offre(2)]) == []

    # Une offre réellement nouvelle est renvoyée, même mélangée à des connues
    troisieme = state.enregistrer_offres(conn, [offre(1), offre(3)])
    assert [o["id"] for o in troisieme] == [3]


def test_enregistrer_offres_date_premiere_vue_et_description(conn):
    state.enregistrer_offres(conn, [offre(7)])
    ligne = conn.execute("SELECT * FROM offres WHERE id = 7").fetchone()
    assert ligne["premiere_vue"] == date.today().isoformat()
    assert ligne["description"] == "Une mission excitante Profil ingénieur"
    assert ligne["url"] == "https://acme.com/careers"


def test_enregistrer_offres_description_absente(conn):
    state.enregistrer_offres(conn, [offre(8, missionDescription=None, missionProfile=None)])
    ligne = conn.execute("SELECT description FROM offres WHERE id = 8").fetchone()
    assert ligne["description"] is None


def test_enregistrer_offres_sans_contact_url(conn):
    sans_url = offre(10)
    del sans_url["contactURL"]
    state.enregistrer_offres(conn, [sans_url])
    ligne = conn.execute("SELECT url FROM offres WHERE id = 10").fetchone()
    assert ligne["url"] is None


def test_entreprise_connue(conn):
    assert not state.entreprise_connue(conn, "ACME")
    state.enregistrer_site(conn, "ACME", "https://acme.com/careers")
    assert state.entreprise_connue(conn, "ACME")
    assert not state.entreprise_connue(conn, "AUTRE")


def test_enregistrer_site_remplace_la_valeur(conn):
    state.enregistrer_site(conn, "ACME", None)
    state.enregistrer_site(conn, "ACME", "https://acme.com")
    lignes = conn.execute("SELECT * FROM entreprises").fetchall()
    assert len(lignes) == 1
    assert lignes[0]["site_carriere"] == "https://acme.com"


def test_entreprises_avec_nombre(conn):
    state.enregistrer_offres(
        conn,
        [
            offre(1, organizationName="ACME"),
            offre(2, organizationName="ACME"),
            offre(3, organizationName="BETA"),
        ],
    )
    state.enregistrer_site(conn, "ACME", "https://acme.com")
    state.enregistrer_site(conn, "BETA", None)
    state.enregistrer_site(conn, "GAMMA", None)

    lignes = state.entreprises_avec_nombre(conn)
    assert [ligne["nom"] for ligne in lignes] == ["ACME", "BETA", "GAMMA"]
    par_nom = {ligne["nom"]: ligne for ligne in lignes}
    assert par_nom["ACME"]["nb_offres"] == 2
    assert par_nom["BETA"]["nb_offres"] == 1
    assert par_nom["BETA"]["site_carriere"] is None
    # Entreprise référencée mais sans offre : compteur à zéro
    assert par_nom["GAMMA"]["nb_offres"] == 0


def test_migration_ajoute_description_a_une_vieille_base(tmp_path):
    chemin = tmp_path / "ancien.db"
    ancienne = sqlite3.connect(chemin)
    ancienne.executescript(
        """
        CREATE TABLE offres (
            id INTEGER PRIMARY KEY,
            entreprise TEXT NOT NULL,
            titre TEXT,
            pays TEXT,
            reference TEXT,
            url TEXT,
            premiere_vue TEXT NOT NULL
        );
        INSERT INTO offres (id, entreprise, premiere_vue) VALUES (1, 'ACME', '2026-01-01');
        """
    )
    ancienne.commit()
    ancienne.close()

    # L'ouverture migre le schéma, de façon idempotente
    for _ in range(2):
        connexion = state.ouvrir(chemin)
        colonnes = {ligne[1] for ligne in connexion.execute("PRAGMA table_info(offres)")}
        assert "description" in colonnes
        connexion.close()

    connexion = state.ouvrir(chemin)
    ligne = connexion.execute("SELECT * FROM offres WHERE id = 1").fetchone()
    assert ligne["entreprise"] == "ACME"
    assert ligne["description"] is None
    connexion.close()