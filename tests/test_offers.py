import scrapping_py.offers as offers


class TestExtraireDescription:
    def test_fusionne_les_deux_champs(self):
        offre = {
            "missionDescription": "  Une mission\n   passionnante ",
            "missionProfile": "Profil  ingénieur",
        }
        assert offers.extraire_description(offre) == "Une mission passionnante Profil ingénieur"

    def test_supprime_les_balises_html(self):
        offre = {"missionDescription": "<p>Mission <b>VIE</b> à l'étranger&nbsp;!</p>"}
        assert offers.extraire_description(offre) == "Mission VIE à l'étranger !"

    def test_champs_absents_retournent_none(self):
        assert offers.extraire_description({}) is None
        offre = {"missionDescription": "   ", "missionProfile": None}
        assert offers.extraire_description(offre) is None

    def test_valeurs_non_texte_ignorees(self):
        assert offers.extraire_description({"missionDescription": 123}) is None

    def test_un_seul_champ_suffit(self):
        offre = {"missionProfile": "Profil recherché"}
        assert offers.extraire_description(offre) == "Profil recherché"


class FakeReponse:
    def __init__(self, data):
        self._data = data

    def raise_for_status(self):
        pass

    def json(self):
        return self._data


class FakeSession:
    """Simule l'API : répond par page, indexée sur la valeur « skip » demandée."""

    def __init__(self, pages):
        self.pages = pages
        self.corps_envoyes = []

    def post(self, url, json=None, timeout=None):
        self.corps_envoyes.append(json)
        return FakeReponse(self.pages[json["skip"]])


class FakeSettings:
    api_url = "https://exemple.fr/api"
    page_size = 2
    pause_secondes = 0
    timeout = 5


def test_recuperer_offres_pagine(monkeypatch):
    monkeypatch.setattr(offers, "settings", FakeSettings())
    session = FakeSession(
        {
            0: {"count": 3, "result": [{"id": 1}, {"id": 2}]},
            2: {"count": 3, "result": [{"id": 3}]},
        }
    )
    resultat = offers.recuperer_offres(session)
    assert [o["id"] for o in resultat] == [1, 2, 3]
    assert len(session.corps_envoyes) == 2
    assert session.corps_envoyes[0]["limit"] == FakeSettings.page_size


def test_recuperer_offres_sans_resultat(monkeypatch):
    monkeypatch.setattr(offers, "settings", FakeSettings())
    session = FakeSession({0: {"count": 0, "result": []}})
    assert offers.recuperer_offres(session) == []
    assert len(session.corps_envoyes) == 1


def test_recuperer_offres_sans_compte_sans_fin_tant_que_ca_remplit(monkeypatch):
    monkeypatch.setattr(offers, "settings", FakeSettings())
    session = FakeSession(
        {
            0: {"result": [{"id": 1}, {"id": 2}]},
            2: {"result": [{"id": 3}]},
            3: {"result": []},
        }
    )
    resultat = offers.recuperer_offres(session)
    assert [o["id"] for o in resultat] == [1, 2, 3]
    assert len(session.corps_envoyes) == 3