import os
import smtplib
from datetime import date
from email.message import EmailMessage
from pathlib import Path

from scrapping_py.config import settings


def ecrire_rapport(nouvelles: list[dict]) -> Path:
    settings.output_dir.mkdir(parents=True, exist_ok=True)
    chemin = settings.output_dir / f"nouvelles_offres_{date.today().isoformat()}.txt"
    lignes = [
        f"- {o['organizationName']} : {o['missionTitle']} "
        f"({o['countryNameEn']}) [réf. {o['reference']}]"
        for o in nouvelles
    ]
    chemin.write_text("\n".join(lignes), encoding="utf-8")
    return chemin


def envoyer_email(sujet: str, corps: str) -> None:
    """Envoie un e-mail si SMTP_HOST, SMTP_USER, SMTP_PASSWORD et ALERT_TO sont définis."""
    hote = os.environ.get("SMTP_HOST")
    if not hote:
        return

    msg = EmailMessage()
    msg["Subject"] = sujet
    msg["From"] = os.environ["SMTP_USER"]
    msg["To"] = os.environ["ALERT_TO"]
    msg.set_content(corps)

    port = int(os.environ.get("SMTP_PORT", "587"))
    with smtplib.SMTP(hote, port) as smtp:
        smtp.starttls()
        smtp.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        smtp.send_message(msg)
