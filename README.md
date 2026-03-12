# NetInventory by Aicha

Application web de gestion d'inventaire réseau développée avec Flask et MySQL.

## Technologies utilisées
- Python 3.12 / Flask
- MySQL 5.7 (Docker)
- Flask-SQLAlchemy, Flask-Login
- Bootstrap 5, Chart.js
- Docker & Docker Compose

## Fonctionnalités
- Authentification avec rôles (Admin / Utilisateur)
- Gestion complète des équipements réseau (CRUD)
- Ping automatique pour vérifier la joignabilité
- Dashboard avec graphiques
- Recherche et filtrage
- Export CSV

## Lancer l'application

### Prérequis
- Docker Desktop installé

### Commande
```bash
docker-compose up --build
```
Puis on ouvre http://localhost:5000

## Architecture
- `app/` : Code source Flask
- `Dockerfile` : Image de l'application
- `docker-compose.yml` : Orchestration des services
- `requirements.txt` : Dépendances Python


