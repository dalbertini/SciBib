# Changelog

Tout changement notable de SciBib est documenté ici.
Le format suit [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/)
et le versionnage sémantique.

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
