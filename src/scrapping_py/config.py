import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()
ROOT = Path(__file__).resolve().parents[2]

@dataclass(frozen=True)
class Settings:
    api_url: str = "https://api-mon-vie-via.businessfrance.fr/api/Offers/search"
    site_url: str = "https://mon-vie-via.businessfrance.fr"
    page_size: int = 6
    pause_secondes: float = 1.5
    timeout: int = 30
    user_agent: str = "Mozilla/5.0 (scraper personnel)"
    output_dir: Path = ROOT / "data" / "output"
    output_file: str = "entreprises_carrieres.xlsx"
    x_api_key: str = os.getenv("X_API_KEY")


FILTRES = {
    "query": None,
    "specializationsIds": ["212", "24"],
    "missionsTypesIds": ["VIE"],
    "teletravail": ["0"],
    "porteEnv": ["0"],
    "activitySectorId": [],
    "missionsDurations": [],
    "geographicZones": [],
    "countriesIds": [],
    "studiesLevelId": [],
    "companiesSizes": [],
    "entreprisesIds": [0],
    "missionStartDate": None,
}

settings = Settings()
