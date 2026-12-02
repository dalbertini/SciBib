# Changelog

Tout changement notable de SciBib est documenté ici.
Le format suit [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/)
et le versionnage sémantique.

## [1.3.0] - 2026-12-02

### Ajouté
- Déploiement Docker : `Dockerfile` (image python:3.12-slim, cache des dépendances,
  `.dockerignore` excluant secrets et données) et `docker-compose.yml` avec deux services —
  `web` (le site) et `reminders` (l'ordonnanceur) — partageant le volume `./data`
  pour la base SQLite, avec healthcheck et redémarrage automatique.
- `scheduler.py` : ordonnanceur APScheduler exécutant les rappels chaque jour
  à `REMIND_AT_HOUR` (8h par défaut), remplaçant le Planificateur de tâches Windows
  dans le déploiement Docker.
- Dépendance `APScheduler>=3.10`.

### Modifié
- `app.py` : hôte et port d'écoute configurables (`HOST`, `PORT`), par défaut
  inchangés (`127.0.0.1:5000`) ; le conteneur Docker force `0.0.0.0`.
- `config.env.example` : documente `REMIND_AT_HOUR` / `REMIND_AT_MINUTE`.

## [1.2.0] - 2026-12-02

### Ajouté
- Page « Paramètres » dans l'admin (`/admin/settings`) : configuration SMTP affichée
  (hôte, port, sécurité SSL/STARTTLS, expéditeur, courriel admin — jamais le mot de passe),
  durées des prêts et fenêtre de rappel, bouton « courriel de test » et bouton
  « simuler les rappels » (dry-run affiché dans la page).
- Couvertures de livres pour les saisies via la BnF et Crossref : tentative de la
  couverture communautaire Open Library par ISBN (`covers.openlibrary.org`),
  masquée proprement si l'image n'existe pas.
- La fiche détaillée d'un livre (`/book/<id>`) affiche désormais la couverture.

## [1.1.0] - 2026-12-01

### Ajouté
- Étiquettes QR imprimables (`/admin/labels`) : page A4 de 3 × 8 étiquettes (70 × 36 mm),
  un QR code vectoriel par livre pointant vers sa fiche, sélection des livres par cases à cocher.
- Dépendance `qrcode` (rendu SVG, sans Pillow).
- Repli BnF pour les ISBN : si Open Library ne connaît pas le livre (typique des bandes
  dessinées et du dépôt légal français), le catalogue général de la BnF est interrogé
  (API SRU, données en réutilisation libre).
- CI : Python 3.15 ajouté à la matrice de test GitHub Actions.

### Modifié
- `app.py` et `reminders.py` chargent automatiquement `config.env` s'il existe à côté du script.
- `reminders.py` : support SMTP SSL (port 465) via `SMTP_SSL`.
- `db.py` : chemin de `library.db` résolu relativement au script (compatible Planificateur de tâches).
- Garde anti-doublon des rappels : colonne `last_reminder_date` (migration automatique),
  un seul courriel de rappel par prêt et par jour.
- `run_reminders.bat` : lancement journalisé (`reminders.log`) pour le Planificateur de tâches Windows.

## [1.0.0] - 2026-11-30

### Ajouté
- Catalogue de livres scientifiques : titre, auteurs, éditeur, année, bureau, propriétaire, catégorie, notes.
- Saisie assistée par **ISBN 10/13** (Open Library) ou **DOI** (Crossref), avec validation de la clé de contrôle.
- Recherche publique sans compte : titre, auteur, éditeur, ISBN, DOI, filtre par bureau.
- Gestion des prêts : emprunteur, courriel, durée, retour, historique par livre.
- Courriels de rappel automatiques (`reminders.py`), bilingues, avec résumé administrateur et mode `--dry-run`.
- Interface bilingue **français / anglais**.
- Administration protégée par mot de passe.
- Base SQLite mono-fichier (`library.db`).
- Licence MIT.
