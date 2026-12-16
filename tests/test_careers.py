from scrapping_py import careers


class TestRacineSiteAts:
    def test_workday_tronque_avant_job(self):
        url = "https://ag.wd3.myworkdayjobs.com/es/Airbus/job/Sevilla/VIE-2027_JR10454223"
        assert careers.racine_site_ats(url) == "https://ag.wd3.myworkdayjobs.com/es/Airbus"

    def test_workday_sans_segment_job(self):
        url = "https://x.myworkdayjobs.com/MaEntreprise"
        assert careers.racine_site_ats(url) == "https://x.myworkdayjobs.com/MaEntreprise"

    def test_sous_domaine_jobs(self):
        assert careers.racine_site_ats("https://jobs.acme.com/offre/1") == "https://jobs.acme.com"

    def test_sous_domaine_career(self):
        assert careers.racine_site_ats("https://career.acme.fr/carrieres") == "https://career.acme.fr"

    def test_sous_domaine_recrut(self):
        assert careers.racine_site_ats("https://recrutement.acme.fr/emplois") == "https://recrutement.acme.fr"

    def test_netloc_sans_mot_cle_retourne_none(self):
        assert careers.racine_site_ats("https://www.acme.com/carrieres") is None


class TestUrlValide:
    def test_non_chaines_de_caracteres(self):
        assert not careers._url_valide(None)
        assert not careers._url_valide(42)
        assert not careers._url_valide([])

    def test_http_et_https_acceptes(self):
        assert careers._url_valide("https://acme.com/carriere")
        assert careers._url_valide("http://acme.com")

    def test_autres_schema_rejetes(self):
        assert not careers._url_valide("ftp://acme.com")
        assert not careers._url_valide("mailto:rh@acme.com")
        assert not careers._url_valide("javascript:alert(1)")

    def test_linkedin_exclu(self):
        assert not careers._url_valide("https://www.linkedin.com/jobs/view/123")


class TestDomaineEntreprise:
    def test_image_ignoree_puis_contact_url(self):
        row = {
            "organizationUrlImage": "https://cdn.acme.com/logo.png",
            "contactURL": "https://acme.com/nous-rejoindre",
        }
        assert careers.domaine_entreprise(row) == "https://acme.com"

    def test_image_seule_retourne_none(self):
        row = {"organizationUrlImage": "https://cdn.acme.com/logo.svg"}
        assert careers.domaine_entreprise(row) is None

    def test_url_ats_workday_ignoree(self):
        row = {"contactURL": "https://ag.wd3.myworkdayjobs.com/Airbus/job/x"}
        assert careers.domaine_entreprise(row) is None

    def test_url_ats_sous_domaine_jobs_ignoree(self):
        row = {"contactURL": "https://jobs.acme.com/offre/1"}
        assert careers.domaine_entreprise(row) is None

    def test_linkedin_ignore(self):
        row = {"contactURL": "https://fr.linkedin.com/company/acme"}
        assert careers.domaine_entreprise(row) is None

    def test_offre_sans_url_retourne_none(self):
        assert careers.domaine_entreprise({}) is None