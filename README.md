# API de téléconsultation — Projet final (Sujet D)

API REST Flask pour une plateforme de prise de rendez-vous médicaux : médecins,
patients, créneaux de disponibilité et rendez-vous.

Le contrat complet, les réponses aux questions de réflexion et le modèle de données
sont documentés dans [`docs/CONCEPTION.md`](docs/CONCEPTION.md) — à lire avant le code.

## Stack technique

- Flask 3 (fabrique d'application, blueprints versionnés `/api/v1`)
- SQLAlchemy + Flask-Migrate (Alembic)
- Marshmallow (validation entrées/sorties)
- Flask-JWT-Extended (access + refresh token, `/me`, contrôle d'accès par rôle)
- Flasgger (OpenAPI / Swagger UI sur `/docs/`)
- Flask-Limiter (limitation de débit sur `/auth/login`)
- Flask-CORS
- pytest + pytest-cov (couverture ≥ 70 %)
- Gunicorn + Docker / docker-compose (PostgreSQL en conteneur)

## Architecture

```
app/
  __init__.py         # fabrique d'application (create_app)
  config.py            # configuration par environnement (dev/test/prod)
  extensions.py         # extensions Flask centralisées
  errors.py             # exceptions métier + gestionnaire d'erreurs global JSON
  models/                # User, Doctor, Patient, Slot, Appointment (SQLAlchemy)
  schemas/                # validation/sérialisation Marshmallow
  services/                # logique métier (aucune route Flask ici)
  routes/                   # blueprints, routes fines qui délèguent aux services
  utils/                     # pagination, tri, décorateurs de rôle
migrations/                   # migrations Alembic (flask-migrate)
tests/                         # conftest.py + tests pytest par ressource
docs/CONCEPTION.md              # contrat HTTP + réponses aux questions de réflexion
```

## Modèle de rôles

Trois rôles : `patient`, `doctor`, `admin` (voir `docs/CONCEPTION.md` Q5 pour le
modèle de données complet). Un compte (`User`) possède soit un profil `Doctor`,
soit un profil `Patient` — créés automatiquement lors de `POST /auth/register`.

## Installation (développement local)

Prérequis : Python 3.11+.

```bash
git clone <url-du-depot> mon-projet-api
cd mon-projet-api
python -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# éditer .env : renseigner SECRET_KEY et JWT_SECRET_KEY (valeurs aléatoires)

export FLASK_APP=run.py          # Windows (PowerShell) : $env:FLASK_APP="run.py"
flask db upgrade                 # crée la base SQLite locale (instance/dev.db)
python run.py                    # démarre sur http://localhost:5000
```

Swagger UI est disponible sur **http://localhost:5000/docs/** en développement.

## Lancer les tests

```bash
source .venv/bin/activate
pytest --cov=app --cov-report=term-missing
```

44 tests (cas nominaux et cas d'erreur), couverture mesurée ≈ 93 % (objectif ≥ 70 %).
Aucune configuration manuelle : les tests utilisent une base SQLite en mémoire
(fixture `app` dans `tests/conftest.py`), indépendante de la base de développement.

## Lancer avec Docker

```bash
cp .env.example .env
# éditer .env : SECRET_KEY, JWT_SECRET_KEY, et au besoin POSTGRES_USER/PASSWORD/DB

docker compose up --build
```

`docker compose up` démarre PostgreSQL, attend qu'il soit prêt (healthcheck), puis
l'API applique automatiquement les migrations (`flask db upgrade`, voir
`docker-entrypoint.sh`) avant de lancer Gunicorn sur `http://localhost:5000`.
En conteneur, `FLASK_ENV=production` par défaut : Swagger UI est désactivé et
`DEBUG=False`, conformément à la checklist de sécurité.

## Parcours de démonstration

Une collection Postman prête à l'emploi est fournie :
[`postman_collection.json`](postman_collection.json). Elle couvre le parcours complet :

1. Inscription d'un médecin (`POST /auth/register`)
2. Inscription d'un patient (`POST /auth/register`)
3. Le médecin crée un créneau (`POST /slots`)
4. Liste publique des médecins et de leurs créneaux
5. Le patient réserve le créneau (`POST /appointments`)
6. Tentative de double réservation du même créneau → `409`
7. Le patient consulte son historique (`GET /patients/me/appointments`)
8. Le médecin consulte ses rendez-vous (`GET /appointments`)
9. Annulation du rendez-vous (`PATCH /appointments/<id>/cancel`)
10. Cas d'erreur : accès sans jeton (`401`), accès à un rendez-vous d'autrui (`404`),
    création de créneau par un patient (`403`)

Les jetons `access_token` sont automatiquement capturés dans les variables de
collection Postman (scripts "Tests" sur les requêtes d'inscription/connexion).

## Endpoints principaux

Voir le tableau complet et les codes de statut dans `docs/CONCEPTION.md` (Question 2).
Résumé :

| Ressource | Routes |
|---|---|
| Auth | `POST /api/v1/auth/register`, `/login`, `/refresh`, `GET /me` |
| Doctors | `GET /doctors`, `GET /doctors/<id>`, `PATCH /doctors/<id>`, `GET /doctors/<id>/slots` |
| Patients | `GET/PATCH /patients/me`, `GET /patients/me/appointments`, `GET /patients/<id>` (admin) |
| Slots | `POST/GET /slots`, `GET/PATCH/DELETE /slots/<id>` |
| Appointments | `POST/GET /appointments`, `GET /appointments/<id>`, `PATCH /appointments/<id>/cancel` |
| Divers | `GET /health` |

## Règles métier implémentées

- Un créneau déjà réservé ne peut pas l'être une seconde fois → `409`
- L'annulation n'est possible que jusqu'à 24h avant le rendez-vous → `422` sinon
- Un patient ne voit que ses propres rendez-vous ; un médecin voit tous les siens
  avec les informations du patient
- `start_time < end_time` et durée du créneau comprise entre 15 et 120 minutes → `422` sinon
- Seul un `doctor` peut créer/modifier/supprimer ses créneaux ; suppression refusée
  si le créneau est déjà réservé → `409`

## Sécurité / durcissement

- CORS restreint aux origines listées dans `CORS_ORIGINS`
- Limitation de débit sur `POST /auth/login` (`LOGIN_RATE_LIMIT`, 5/min par défaut)
- En-têtes de sécurité (`X-Content-Type-Options`, `X-Frame-Options`, etc.) sur
  toutes les réponses
- Journalisation de chaque requête (méthode, chemin, statut, durée)
- `GET /health` teste réellement la connexion à la base (`SELECT 1`)
- Aucun secret en dur : tout passe par des variables d'environnement (voir
  `.env.example`) ; `DEBUG=False` en configuration `production`

## Checklist avant rendu

- [x] `flask db upgrade` s'exécute sans erreur sur une base vide
- [x] `pytest` passe à 100 % avec une couverture ≥ 70 % (≈93 %)
- [x] toutes les réponses d'erreur sont en JSON (`app/errors.py`)
- [x] les routes protégées renvoient 401 sans jeton
- [x] les routes réservées (rôle) renvoient 403 pour un rôle non autorisé
- [x] aucun secret dans le code source
- [x] `DEBUG=False` en configuration production
- [x] `/docs/` accessible en mode développement (désactivé en production)
- [x] `docker compose up` démarre l'API et sa base sans intervention manuelle
- [x] `/health` renvoie 200 et teste réellement la base
- [x] le README explique comment installer et tester
- [x] historique Git lisible (commits atomiques par étape)
