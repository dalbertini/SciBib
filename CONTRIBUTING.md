# Contribuer à SciBib 🤝

Merci de votre intérêt pour SciBib !

## Comment contribuer

1. **Forkez** le projet puis clonez votre fork.
2. Créez une branche : `git checkout -b ma-fonctionnalite`.
3. Installez l'environnement :
   ```bash
   python -m venv venv
   source venv/bin/activate    # Windows : venv\Scripts\activate
   pip install -r requirements.txt
   ```
4. Développez, en gardant le code **compatible Python 3.9+** et
   l'interface **bilingue français / anglais** (mettez à jour
   `translations.py`).
5. Vérifiez que l'application démarre : `python app.py`.
6. Commitez avec un message clair, poussez, puis ouvrez une **Pull Request**.

## Idées de contributions bienvenues

- Comptes multiples et rôles pour l'administration
- Authentification LDAP / SSO
- Export CSV du catalogue, codes-barres
- Réservations de livres, statistiques d'emprunt
- Améliorations d'accessibilité et traductions supplémentaires

## Règles

- Soyez bienveillants : ce projet est maintenu par des chercheurs sur leur
  temps libre.
- Signalez les failles de sécurité par message privé plutôt que dans une
  issue publique.
- Licence MIT : toute contribution l'accepte implicitement.
