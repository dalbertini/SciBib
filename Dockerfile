# ---- Étape 1 : image de base ----------------------------------------------
# Image Python officielle, version 3.12 « slim » : le minimum pour faire tourner
# Python sous Linux (~150 Mo au lieu de ~1 Go pour l'image complète).
# On fixe la version mineure (3.12-slim et pas slim tout court) pour que le
# build soit reproductible : même image, même comportement, dans 2 ans.
FROM python:3.12-slim

# ---- Étape 2 : métadonnées -------------------------------------------------
LABEL org.opencontainers.image.title="SciBib" \
      org.opencontainers.image.description="Bibliothèque scientifique du laboratoire" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.source="https://github.com/dalbertini/SciBib"

# ---- Étape 3 : répertoire de travail ---------------------------------------
# /app est le dossier « projet » à l'intérieur du conteneur.
WORKDIR /app

# ---- Étape 4 : dépendances (couche mise en cache) ---------------------------
# On copie requirements.txt SEUL d'abord : Docker met chaque instruction en
# cache par couche. Tant que requirements.txt ne change pas, la coûteuse
# installation pip n'est pas relancée à chaque build du code.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ---- Étape 5 : le code ------------------------------------------------------
# Copie de tout le projet (filtré par .dockerignore).
COPY . .

# ---- Étape 6 : démarrage ----------------------------------------------------
# Le conteneur n'a pas de bash interactif : il exécute cette commande au
# démarrage, et s'arrête si elle s'arrête. HOST=0.0.0.0 est indispensable :
# dans un conteneur, 127.0.0.1 signifierait « moi, conteneur, tout seul ».
ENV HOST=0.0.0.0 PORT=5000
EXPOSE 5000
CMD ["python", "app.py"]
