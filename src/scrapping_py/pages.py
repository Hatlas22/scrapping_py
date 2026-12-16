import html
from datetime import date
from pathlib import Path

from scrapping_py import state
from scrapping_py.config import ROOT, settings

DOCS = ROOT / "docs"

# Longueur maximale de la description affichée dans le tableau ;
# le texte complet reste accessible via l'attribut title.
LONGUEUR_DESCRIPTION = 220

FILTRE_JS = """
const champ = document.getElementById('filtre');
champ.addEventListener('input', () => {
  const q = champ.value.toLowerCase();
  document.querySelectorAll('tbody tr').forEach(tr => {
    tr.style.display = tr.textContent.toLowerCase().includes(q) ? '' : 'none';
  });
});
"""

# Applique le thème mémorisé avant le premier rendu (évite le flash du mauvais thème).
THEME_INIT_JS = """
(function () {
  try {
    var theme = localStorage.getItem('theme-vie');
    if (theme === 'clair' || theme === 'sombre') {
      document.documentElement.setAttribute('data-theme', theme);
    }
  } catch (e) {}
})();
"""

# Bascule manuelle : le choix enregistré prime sur la préférence système,
# qui sert de repli tant qu'aucun choix n'a été mémorisé.
THEME_JS = """
(function () {
  var bouton = document.getElementById('bascule-theme');
  var medias = window.matchMedia('(prefers-color-scheme: dark)');

  function themeEnregistre() {
    try {
      var theme = localStorage.getItem('theme-vie');
      return theme === 'clair' || theme === 'sombre' ? theme : null;
    } catch (e) {
      return null;
    }
  }

  function themeActuel() {
    return themeEnregistre() || (medias.matches ? 'sombre' : 'clair');
  }

  function majBouton() {
    var sombre = themeActuel() === 'sombre';
    bouton.textContent = sombre ? '☀' : '☾';
    bouton.title = sombre ? 'Passer au thème clair' : 'Passer au thème sombre';
    bouton.setAttribute('aria-label', bouton.title);
  }

  bouton.addEventListener('click', function () {
    var suivant = themeActuel() === 'sombre' ? 'clair' : 'sombre';
    try {
      localStorage.setItem('theme-vie', suivant);
    } catch (e) {}
    document.documentElement.setAttribute('data-theme', suivant);
    majBouton();
  });

  // Suit le système tant qu'aucun choix manuel n'a été mémorisé.
  medias.addEventListener('change', majBouton);
  majBouton();
})();
"""


def _echap(valeur) -> str:
    return html.escape("" if valeur is None else str(valeur))


def _lien(url: str | None, libelle: str) -> str:
    # On n'accepte que http(s) pour éviter les liens javascript:
    if url and url.startswith("http"):
        return f'<a href="{_echap(url)}" target="_blank" rel="noopener">{_echap(libelle)}</a>'
    return ""


def _url_page_offre(offre_id) -> str:
    """Page publique de l'offre sur Mon VIE Via (motif de route vérifié : /offres/{id})."""
    return f"{settings.site_url}/offres/{offre_id}"


def _tronquer(texte: str, limite: int = LONGUEUR_DESCRIPTION) -> str:
    """Coupe la description sur un mot complet si possible, avec une ellipse finale."""
    if len(texte) <= limite:
        return texte
    coupe = texte[:limite]
    if " " in coupe:
        coupe = coupe.rsplit(" ", 1)[0]
    return coupe.rstrip() + "…"


def _cellule_description(description) -> str:
    """Cellule « Description » : aperçu tronqué, texte complet en info-bulle."""
    attributs = 'class="description" data-libelle="Description"'
    if not description:
        return f"<td {attributs}>—</td>"
    complet = str(description)
    apercu = _tronquer(complet)
    if apercu == complet:
        return f"<td {attributs}>{_echap(complet)}</td>"
    return f'<td {attributs} title="{_echap(complet)}">{_echap(apercu)}</td>'


def _cellule_liens(o) -> str:
    """Lien « Annonce » toujours présent, complété du lien entreprise s'il est utile."""
    liens = [_lien(_url_page_offre(o["id"]), "Annonce")]
    url = o["url"]
    if url and url.startswith("http"):
        # Une offre LinkedIn n'est pas un site carrières : on labellise autrement.
        libelle = "LinkedIn" if "linkedin.com" in url else "Site carrières"
        site = _lien(url, libelle)
        if site:
            liens.append(site)
    return f'<td class="liens" data-libelle="Liens">{" ".join(liens)}</td>'


def _page(titre: str, corps: str, script: str = "") -> str:
    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_echap(titre)}</title>
<link rel="stylesheet" href="style.css">
<script>{THEME_INIT_JS}</script>
</head>
<body>
<div class="container">
  <header class="entete">
    <div class="entete-textes">
      <h1>{_echap(titre)}</h1>
      <p class="sous-titre">Suivi des offres VIE et des sites carrières</p>
    </div>
    <button id="bascule-theme" type="button" aria-label="Changer de thème">☾</button>
  </header>
  <nav class="onglets" aria-label="Pages du site">
    <a href="index.html">Offres</a>
    <a href="entreprises.html">Entreprises</a>
  </nav>
  <main class="carte">
{corps}
  </main>
  <footer class="pied">
    <p class="maj">Mis à jour le {date.today().isoformat()}</p>
  </footer>
</div>
<script>{THEME_JS}
{script}</script>
</body>
</html>
"""


def _page_offres(offres, aujourdhui: str) -> str:
    lignes = []
    nb_nouvelles = 0
    for o in offres:
        nouvelle = o["premiere_vue"] == aujourdhui
        nb_nouvelles += nouvelle
        classe = ' class="nouvelle"' if nouvelle else ""
        badge = ' <span class="badge">NOUVEAU</span>' if nouvelle else ""
        lignes.append(
            f"<tr{classe}>"
            f"<td data-libelle='Date'>{_echap(o['premiere_vue'])}{badge}</td>"
            f"<td data-libelle='Entreprise'>{_echap(o['entreprise'])}</td>"
            f"<td data-libelle='Titre'>{_echap(o['titre'])}</td>"
            f"<td data-libelle='Pays'>{_echap(o['pays'])}</td>"
            f"<td class='cellule-ref' data-libelle='Réf.'>{_echap(o['reference'])}</td>"
            f"{_cellule_description(o['description'])}"
            f"{_cellule_liens(o)}"
            "</tr>"
        )

    corps = (
        "<input id='filtre' placeholder='Filtrer (entreprise, titre, pays, description)…'>"
        f"<p class='resume'>{len(offres)} offres, dont "
        f"<strong>{nb_nouvelles}</strong> nouvelle(s).</p>"
        "<div class='tableau-defilement'><table class='tableau-offres'>"
        "<thead><tr>"
        "<th>Première vue</th><th>Entreprise</th><th>Titre</th>"
        "<th>Pays</th><th>Réf.</th><th>Description</th><th>Liens</th>"
        "</tr></thead><tbody>"
        + "".join(lignes)
        + "</tbody></table></div>"
    )
    return _page("Offres VIE", corps, FILTRE_JS)


def _page_entreprises(entreprises) -> str:
    lignes = []
    for e in entreprises:
        site = _lien(e["site_carriere"], e["site_carriere"]) or "—"
        lignes.append(
            f"<tr><td data-libelle='Entreprise'>{_echap(e['nom'])}</td>"
            f"<td data-libelle='Site'>{site}</td>"
            f"<td data-libelle='Offres'>{e['nb_offres']}</td></tr>"
        )

    corps = (
        "<input id='filtre' placeholder='Filtrer une entreprise…'>"
        f"<p class='resume'>{len(entreprises)} entreprises référencées.</p>"
        "<div class='tableau-defilement'><table class='tableau-entreprises'>"
        "<thead><tr>"
        "<th>Entreprise</th><th>Site carrières</th><th>Offres ouvertes</th>"
        "</tr></thead><tbody>"
        + "".join(lignes)
        + "</tbody></table></div>"
    )
    return _page("Sites carrières", corps, FILTRE_JS)


def generer_pages(conn, dossier: Path = DOCS) -> None:
    dossier.mkdir(parents=True, exist_ok=True)
    aujourdhui = date.today().isoformat()

    (dossier / "index.html").write_text(
        _page_offres(state.toutes_les_offres(conn), aujourdhui), encoding="utf-8"
    )
    (dossier / "entreprises.html").write_text(
        _page_entreprises(state.entreprises_avec_nombre(conn)), encoding="utf-8"
    )
    # Indique à GitHub Pages de ne pas passer par Jekyll
    (dossier / ".nojekyll").touch()