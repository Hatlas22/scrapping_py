import sqlite3
from datetime import date
from pathlib import Path

from scrapping_py.config import ROOT
from scrapping_py.offers import extraire_description

DB_PATH = ROOT / "data" / "state.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS offres (
    id INTEGER PRIMARY KEY,
    entreprise TEXT NOT NULL,
    titre TEXT,
    pays TEXT,
    reference TEXT,
    url TEXT,
    premiere_vue TEXT NOT NULL,
    description TEXT
);
CREATE TABLE IF NOT EXISTS entreprises (
    nom TEXT PRIMARY KEY,
    site_carriere TEXT,
    verifie_le TEXT NOT NULL
);
"""


def _migrer(conn: sqlite3.Connection) -> None:
    """Ajoute les colonnes manquantes aux tables déjà existantes (idempotent)."""
    colonnes = {ligne[1] for ligne in conn.execute("PRAGMA table_info(offres)")}
    if "description" not in colonnes:
        conn.execute("ALTER TABLE offres ADD COLUMN description TEXT")
        conn.commit()


def ouvrir(chemin: Path = DB_PATH) -> sqlite3.Connection:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(chemin)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    _migrer(conn)
    return conn


def est_vide(conn: sqlite3.Connection) -> bool:
    return conn.execute("SELECT COUNT(*) FROM offres").fetchone()[0] == 0


def enregistrer_offres(conn: sqlite3.Connection, offres: list[dict]) -> list[dict]:
    """Enregistre les offres inconnues et renvoie uniquement les nouvelles."""
    connues = {row["id"] for row in conn.execute("SELECT id FROM offres")}
    nouvelles = [o for o in offres if o["id"] not in connues]
    aujourdhui = date.today().isoformat()
    conn.executemany(
        "INSERT OR IGNORE INTO offres "
        "(id, entreprise, titre, pays, reference, url, premiere_vue, description) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (
                o["id"],
                o["organizationName"],
                o["missionTitle"],
                o["countryNameEn"],
                o["reference"],
                o.get("contactURL") or None,
                aujourdhui,
                extraire_description(o),
            )
            for o in nouvelles
        ],
    )
    conn.commit()
    return nouvelles


def entreprise_connue(conn: sqlite3.Connection, nom: str) -> bool:
    return conn.execute("SELECT 1 FROM entreprises WHERE nom = ?", (nom,)).fetchone() is not None


def enregistrer_site(conn: sqlite3.Connection, nom: str, site: str | None) -> None:
    conn.execute(
        "INSERT OR REPLACE INTO entreprises (nom, site_carriere, verifie_le) VALUES (?, ?, ?)",
        (nom, site, date.today().isoformat()),
    )
    conn.commit()


def toutes_les_offres(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM offres ORDER BY premiere_vue DESC, entreprise, titre"
    ).fetchall()


def entreprises_avec_nombre(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        """
        SELECT e.nom, e.site_carriere, COUNT(o.id) AS nb_offres
        FROM entreprises e
        LEFT JOIN offres o ON o.entreprise = e.nom
        GROUP BY e.nom, e.site_carriere
        ORDER BY e.nom
        """
    ).fetchall()
