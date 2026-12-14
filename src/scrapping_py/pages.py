import html
from datetime import date
from pathlib import Path

from scrapping_py import state
from scrapping_py.config import ROOT

DOCS = ROOT / "docs"

FILTRE_JS = """
const champ = document.getElementById('filtre');
champ.addEventListener('input', () => {
  const q = champ.value.toLowerCase();
  document.querySelectorAll('tbody tr').forEach(tr => {
    tr.style.display = tr.textContent.toLowerCase().includes(q) ? '' : 'none';
  });
});
"""


def _echap(valeur) -> str:
    return html.escape("" if valeur is None else str(valeur))


def _lien(url: str | None, libelle: str) -> str:
    # On n'accepte que http(s) pour éviter les liens javascript:
    if url and url.startswith("http"):
        return f'<a href="{_echap(url)}" target="_blank" rel="noopener">{libelle}</a>'
    return ""


def _page(titre: str, corps: str, script: str = "") -> str:
    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_echap(titre)}</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<div class="container">
  <div class="header">
    <h1>{_echap(titre)}</h1>
    <p>Carrières VIE - Suivi des offres d'entreprises</p>
  </div>
  <nav>
    <a href="index.html">Offres</a> | <a href="entreprises.html">Entreprises</a>
  </nav>
  <div class="card">
    {corps}
  </div>
  <div class="footer">
    <p class="maj">Mis à jour le {date.today().isoformat()}</p>
  </div>
</div>
<script>{script}</script>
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
            f"<td>{_echap(o['premiere_vue'])}{badge}</td>"
            f"<td>{_echap(o['entreprise'])}</td>"
            f"<td>{_echap(o['titre'])}</td>"
            f"<td>{_echap(o['pays'])}</td>"
            f"<td>{_echap(o['reference'])}</td>"
            f"<td>{_lien(o['url'], 'Voir')}</td>"
            "</tr>"
        )

    corps = (
        "<input id='filtre' placeholder='Filtrer (entreprise, titre, pays)…'>"
        f"<p>{len(offres)} offres, dont <strong>{nb_nouvelles}</strong> nouvelle(s).</p>"
        "<table><thead><tr>"
        "<th>Première vue</th><th>Entreprise</th><th>Titre</th>"
        "<th>Pays</th><th>Réf.</th><th>Annonce</th>"
        "</tr></thead><tbody>"
        + "".join(lignes)
        + "</tbody></table>"
    )
    return _page("Offres VIE", corps, FILTRE_JS)


def _page_entreprises(entreprises) -> str:
    lignes = []
    for e in entreprises:
        site = _lien(e["site_carriere"], _echap(e["site_carriere"])) or "—"
        lignes.append(
            f"<tr><td>{_echap(e['nom'])}</td><td>{site}</td>"
            f"<td>{e['nb_offres']}</td></tr>"
        )

    corps = (
        "<input id='filtre' placeholder='Filtrer une entreprise…'>"
        f"<p>{len(entreprises)} entreprises.</p>"
        "<table><thead><tr>"
        "<th>Entreprise</th><th>Site carrières</th><th>Offres ouvertes</th>"
        "</tr></thead><tbody>"
        + "".join(lignes)
        + "</tbody></table>"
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
