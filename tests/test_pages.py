from datetime import date

from scrapping_py import pages

AUJOURDHUI = date.today().isoformat()


def ligne_offre(id_: int = 1, premiere_vue: str = "2000-01-01", **surcharge):
    """Construit une ligne de la table « offres » telle que renvoyée par SQLite."""
    donnees = {
        "id": id_,
        "premiere_vue": premiere_vue,
        "entreprise": "ACME",
        "titre": "Développeur",
        "pays": "SPAIN",
        "reference": f"VIE{id_}",
        "url": None,
        "description": None,
    }
    donnees.update(surcharge)
    return donnees


class TestEchap:
    def test_echappe_le_html(self):
        assert pages._echap('<script>alert("x")</script>') == (
            "&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;"
        )

    def test_none_devient_une_chaine_vide(self):
        assert pages._echap(None) == ""

    def test_convertit_les_valeurs_non_texte(self):
        assert pages._echap(42) == "42"


class TestLien:
    def test_lien_http(self):
        assert pages._lien("https://acme.com", "Voir") == (
            '<a href="https://acme.com" target="_blank" rel="noopener">Voir</a>'
        )

    def test_rejette_les_url_javascript(self):
        assert pages._lien("javascript:alert(1)", "Voir") == ""

    def test_rejette_none_et_chaine_vide(self):
        assert pages._lien(None, "Voir") == ""
        assert pages._lien("", "Voir") == ""

    def test_echappe_le_libelle_et_l_url(self):
        resultat = pages._lien("https://acme.com/?a=1&b=2", "A & B")
        assert "https://acme.com/?a=1&amp;b=2" in resultat
        assert "A &amp; B" in resultat


def test_url_page_offre():
    assert pages._url_page_offre(249722) == (
        "https://mon-vie-via.businessfrance.fr/offres/249722"
    )


class TestTronquer:
    def test_texte_court_inchange(self):
        assert pages._tronquer("Bonjour", 10) == "Bonjour"

    def test_coupe_sur_un_mot_complet_avec_ellipse(self):
        texte = "un deux trois quatre cinq six"
        resultat = pages._tronquer(texte, 14)
        assert resultat == "un deux trois…"
        assert texte.startswith(resultat[:-1])

    def test_sans_espace_coupe_net(self):
        assert pages._tronquer("abcdefghij", 3) == "abc…"


class TestCelluleDescription:
    def test_absente_affiche_un_tiret(self):
        for valeur in (None, ""):
            cellule = pages._cellule_description(valeur)
            assert cellule.endswith(">—</td>")
            assert "data-libelle" in cellule

    def test_courte_sans_info_bulle(self):
        cellule = pages._cellule_description("Courte")
        assert ">Courte</td>" in cellule
        assert "title=" not in cellule

    def test_longue_tronquee_texte_complet_en_info_bulle(self):
        description = "mot " * 100
        cellule = pages._cellule_description(description)
        assert "…" in cellule
        assert f'title="{pages._echap(description)}"' in cellule

    def test_echappe_le_html(self):
        cellule = pages._cellule_description("<b>Gras</b>")
        assert "<b>" not in cellule
        assert "&lt;b&gt;Gras&lt;/b&gt;" in cellule


class TestPageOffres:
    def test_badge_nouveau_seulement_pour_aujourdhui(self):
        offres = [
            ligne_offre(1, premiere_vue=AUJOURDHUI),
            ligne_offre(2, premiere_vue="2020-05-05"),
        ]
        html_ = pages._page_offres(offres, AUJOURDHUI)
        assert html_.count('class="nouvelle"') == 1
        assert html_.count("NOUVEAU") == 1
        assert "2 offres" in html_
        assert "<strong>1</strong> nouvelle(s)" in html_

    def test_lien_annonce_toujours_present(self):
        html_ = pages._page_offres([ligne_offre(249722)], AUJOURDHUI)
        assert "https://mon-vie-via.businessfrance.fr/offres/249722" in html_
        assert ">Annonce</a>" in html_

    def test_site_carrieres_affiche_si_url_valide(self):
        html_ = pages._page_offres([ligne_offre(1, url="https://acme.com/careers")], AUJOURDHUI)
        assert ">Site carrières</a>" in html_

    def test_lien_linkedin_labellise_separement(self):
        html_ = pages._page_offres(
            [ligne_offre(1, url="https://www.linkedin.com/jobs/view/1")], AUJOURDHUI
        )
        assert ">LinkedIn</a>" in html_
        assert "Site carrières" not in html_

    def test_url_non_http_sans_lien_site_carrieres(self):
        html_ = pages._page_offres([ligne_offre(1, url="rh@acme.com")], AUJOURDHUI)
        assert "Site carrières" not in html_
        # Le lien Annonce reste présent malgré tout
        assert ">Annonce</a>" in html_

    def test_description_affichee_ou_tiret(self):
        avec = pages._page_offres([ligne_offre(1, description="Une belle mission")], AUJOURDHUI)
        assert "Une belle mission" in avec
        sans = pages._page_offres([ligne_offre(2)], AUJOURDHUI)
        assert ">—</td>" in sans

    def test_echappement_des_donnees(self):
        html_ = pages._page_offres([ligne_offre(1, entreprise='<Acme & "Co">')], AUJOURDHUI)
        assert "&lt;Acme &amp; &quot;Co&quot;&gt;" in html_

    def test_filtre_et_feuille_de_style_presents(self):
        html_ = pages._page_offres([], AUJOURDHUI)
        assert "id='filtre'" in html_
        assert 'href="style.css"' in html_
        # Plus de style en ligne : tout vit dans style.css
        assert "<style>" not in html_

    def test_bascule_de_theme_presente(self):
        html_ = pages._page_offres([], AUJOURDHUI)
        assert 'id="bascule-theme"' in html_
        assert "data-theme" in html_
        assert "localStorage" in html_

    def test_cellules_preparees_pour_le_mobile(self):
        html_ = pages._page_offres([ligne_offre(1)], AUJOURDHUI)
        # Chaque cellule porte un libellé réutilisé comme étiquette sur téléphone
        assert html_.count("data-libelle") == 7
        assert "tableau-offres" in html_


class TestPageEntreprises:
    def test_site_lien_ou_tiret(self):
        entreprises = [
            {"nom": "ACME", "site_carriere": "https://acme.com/careers", "nb_offres": 3},
            {"nom": "BETA", "site_carriere": None, "nb_offres": 0},
        ]
        html_ = pages._page_entreprises(entreprises)
        assert '<a href="https://acme.com/careers"' in html_
        assert "BETA" in html_
        assert ">—</td>" in html_
        assert "id='filtre'" in html_
        assert "tableau-entreprises" in html_