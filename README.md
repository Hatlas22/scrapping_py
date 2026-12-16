# Scrapping VIE

Outil personnel de veille sur les offres de Volontariat International en Entreprise
(V.I.E) publiées par Business France sur [Mon VIE Via](https://mon-vie-via.businessfrance.fr).

## Ce que ça fait

- Récupère toutes les offres VIE via l'API JSON de Mon VIE Via.
- Détecte les nouvelles offres et mémorise leur date de première détection.
- Pour chaque nouvelle entreprise, résout son site carrières (ATS, page « careers »…).
- Génère deux pages statiques publiées sur GitHub Pages :
  - `docs/index.html` — la liste des offres (avec lien vers l'annonce Mon VIE Via,
    site carrières et description) ;
  - `docs/entreprises.html` — les entreprises et leur site carrières.
- Envoie un e-mail de synthèse lorsqu'il y a des nouveautés.

## Comment ça marche

Un workflow GitHub Actions ([`.github/workflows/scrapping.yaml`](.github/workflows/scrapping.yaml))
exécute le scrapping tous les jours à 07:00 UTC :

1. `uv run scrapping-py` interroge l'API, déduplique grâce à la base SQLite
   `data/state.db`, résout les sites carrières manquants puis régénère les pages `docs/`.
2. Les fichiers modifiés (`data/state.db`, `docs/`) sont commités et poussés ;
   GitHub Pages publie alors les pages à jour.
3. Si de nouvelles offres sont détectées, un rapport est écrit dans `data/outputs/`
   et envoyé par e-mail. La première exécution n'envoie pas d'alerte.

## Configuration

Les secrets se règlent via un fichier `.env` en local, ou via les secrets du dépôt
pour GitHub Actions :

| Variable        | Obligatoire | Rôle                                          |
| --------------- | ----------- | --------------------------------------------- |
| `X_API_KEY`     | oui         | Clé d'API Mon VIE Via (en-tête `X-Api-Key`)   |
| `SMTP_HOST`     | non         | Serveur SMTP pour les alertes par e-mail      |
| `SMTP_PORT`     | non         | Port SMTP (par défaut `587`, avec STARTTLS)   |
| `SMTP_USER`     | non         | Utilisateur SMTP                              |
| `SMTP_PASSWORD` | non         | Mot de passe SMTP                             |
| `ALERT_TO`      | non         | Destinataire des alertes                      |

Sans les variables SMTP, l'outil fonctionne normalement mais n'envoie aucun e-mail.

## Lancer en local

Nécessite [uv](https://docs.astral.sh/uv/) et Python 3.14.

```bash
uv sync --locked
uv run scrapping-py
```

Le programme peut être relancé sans risque : seules les offres inconnues sont
enregistrées et seules les entreprises non encore résolues sont cherchées sur le web.

## Développement

```bash
uv run pytest          # tests unitaires
uv run ruff check .    # lint
```
