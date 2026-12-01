# 📚 SciBib

**La bibliothèque scientifique de votre laboratoire, simple et libre.**

[![Tests](https://github.com/dalbertini/SciBib/actions/workflows/tests.yml/badge.svg)](https://github.com/dalbertini/SciBib/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org)
[![Flask](https://img.shields.io/badge/framework-Flask-222.svg)](https://flask.palletsprojects.com)

> 🇫🇷 [Français](#-scibib) · 🇬🇧 [English below](#-scibib-english)

---

## 🇫🇷 Qu'est-ce que SciBib ?

SciBib est une application web légère pour **référencer les livres
scientifiques d'un laboratoire** : qui en est propriétaire, dans quel bureau
ils se trouvent, et **qui les a empruntés** — avec des **courriels de rappel
automatiques** avant l'échéance du prêt.

Conçue pour les laboratoires de recherche : installation en cinq minutes,
aucune infrastructure lourde, une base SQLite mono-fichier à sauvegarder.

## ✨ Fonctionnalités

- 🔍 **Recherche publique** (lecture seule, sans compte) sur l'intranet :
  titre, auteur, éditeur, ISBN, DOI, avec filtre par bureau.
- 📖 **Saisie assistée** : entrez un **ISBN 10/13** ou un **DOI**, SciBib
  récupère automatiquement titre, auteurs, éditeur, année et couverture depuis
  [Open Library](https://openlibrary.org), [Crossref](https://www.crossref.org)
  et le [catalogue général de la BnF](https://api.bnf.fr/fr/api-sru-catalogue-general)
  (repli pour les ouvrages français et bandes dessinées, données en réutilisation libre).
- 📍 **Localisation** : chaque livre est rattaché à un bureau et à son
  propriétaire (le laboratoire).
- 📬 **Prêts et rappels** : emprunteur, courriel, durée, retour, historique
  complet ; `reminders.py` envoie les rappels à échéance et un résumé à
  l'administrateur (mode `--dry-run` pour tester).
- 🌍 **Bilingue français / anglais**, commutable en un clic.
- 🏷️ **Étiquettes QR** : page A4 imprimable (3 × 8 étiquettes), un QR code
  par livre pointant vers sa fiche, à coller sur la tranche.
- 🔐 **Administration** protégée par mot de passe.
- 💾 **SQLite** : un seul fichier `library.db`, sauvegarde triviale.
- ⚖️ **Licence MIT** (bascule possible vers CeCILL).

## 🚀 Démarrage rapide

```bash
# 1. Dépendances
python -m venv venv
source venv/bin/activate        # Windows : venv\Scripts\activate
pip install -r requirements.txt

# 2. Configuration (voir config.env.example)
export ADMIN_PASSWORD=votremotdepasse     # Windows cmd : set ADMIN_PASSWORD=...
export SECRET_KEY=une-longue-chaine-aleatoire

# 3. Lancement
python app.py
```

Le site est alors accessible sur <http://127.0.0.1:5000>.

Pour l'exposer à l'intranet du laboratoire, remplacez dans `app.py`
`host="127.0.0.1"` par `host="0.0.0.0"` et laissez le pare-feu filtrer les
accès externes.

## 📬 Planifier les rappels

```bash
python reminders.py --dry-run   # tester sans envoyer
python reminders.py              # envoi réel (SMTP à configurer)
```

- **Linux (cron)** : `0 8 * * * cd /chemin/scibib && python reminders.py`
- **Windows** : Planificateur de tâches → tâche quotidienne vers `python.exe reminders.py`

## 🗂️ Structure du projet

```
app.py               Application Flask (routes publiques et administration)
db.py                Schéma et accès SQLite (livres, prêts)
lookup.py            Interrogation Open Library (ISBN) et Crossref (DOI)
reminders.py         Courriels de rappel des prêts
translations.py     Interface bilingue FR/EN
templates/           Pages HTML (Jinja2)
static/style.css     Feuille de style
config.env.example   Variables de configuration (SMTP, mots de passe)
```

## 🔭 Feuille de route

- [ ] Comptes multiples et rôles pour l'administration
- [ ] Authentification LDAP / SSO
- [ ] Export CSV du catalogue et codes-barres
- [ ] Réservations de livres
- [ ] Statistiques d'emprunt

Les contributions sont bienvenues — voir [CONTRIBUTING.md](CONTRIBUTING.md).

## ⚖️ Licence

Distribué sous licence [MIT](LICENSE). Vous pouvez librement la remplacer
par la licence **CeCILL** (compatibilité GPL française) pour une diffusion
publique en France.

---

## 🇬🇧 SciBib (English)

**Your laboratory's scientific library, simple and open source.**

SciBib is a lightweight web application to **catalogue a research
laboratory's scientific books**: who owns them, which office they live in,
and **who borrowed them** — with **automatic email reminders** before loans
are due.

Built for research labs: five-minute setup, no heavy infrastructure, a
single-file SQLite database.

### Features

- 🔍 **Public search** (read-only, no account) on the intranet: title, author,
  publisher, ISBN, DOI, with an office filter.
- 📖 **Assisted entry**: type an **ISBN 10/13** or a **DOI** and SciBib
  fetches title, authors, publisher, year and cover from
  [Open Library](https://openlibrary.org), [Crossref](https://www.crossref.org)
  and the [BnF general catalogue](https://api.bnf.fr/fr/api-sru-catalogue-general)
  (fallback for French books and comics, open data).
- 📬 **Loans & reminders**: borrower, email, duration, returns, full history;
  `reminders.py` sends due-date reminders and an admin digest
  (`--dry-run` mode to test).
- 🌍 **French / English** interface, one click to switch.
- 🏷️ **QR labels**: printable A4 page (3 × 8 labels), one QR code per book
  pointing to its page, to stick on the spine.
- 🔐 Password-protected **administration**.
- 💾 Single-file **SQLite** database.
- ⚖️ **MIT license** (CeCILL switch possible).

### Quick start

```bash
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
export ADMIN_PASSWORD=yourpassword                 # Windows cmd: set ADMIN_PASSWORD=...
python app.py
```

Then open <http://127.0.0.1:5000>. See [CONTRIBUTING.md](CONTRIBUTING.md)
to contribute, and the French section above for scheduling reminders.

### License

Released under the [MIT License](LICENSE).
