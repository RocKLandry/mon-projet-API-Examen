# Conception — API de téléconsultation (Sujet D)

Ce document répond aux questions de réflexion des étapes 0 et 1 de l'énoncé.
Il doit être lu **avant** le code : il en est le contrat.

---

## Question 1 — Choix du sujet et justification (5 lignes)

Sujet retenu : **Sujet D — API de santé (téléconsultation)**.

Ce sujet a été choisi car il combine plusieurs familles de règles métier rarement
réunies dans un seul projet pédagogique : de la **contrainte temporelle** (chevauchement
de créneaux, délai d'annulation de 24h, durée bornée entre 15 et 120 minutes), de la
**visibilité conditionnelle par rôle** (un patient ne voit que ses propres rendez-vous,
un médecin voit tous les siens avec les données de ses patients), et une **relation
d'exclusivité** entre `Slot` et `Appointment` (un créneau ne peut être réservé qu'une
seule fois, ce qui impose une vérification d'état avant écriture — donc un vrai cas de
concurrence à anticiper). C'est un bon terrain pour illustrer la différence entre
validation de format (Marshmallow) et validation de règle métier (couche service),
qui est l'un des points les plus mal maîtrisés par les débutants sur Flask.

---

## Question 2 — Contrat des ressources

Toutes les routes sont préfixées par `/api/v1`. Authentification par JWT (Bearer)
sauf mention "public".

### Auth

| Méthode | URL | Corps | Statut succès | Description |
|---|---|---|---|---|
| POST | `/auth/register` | `email, password, role, ...profil` | 201 | Inscription patient ou médecin |
| POST | `/auth/login` | `email, password` | 200 | Connexion — retourne access + refresh token |
| POST | `/auth/refresh` | — (refresh token) | 200 | Nouveau token d'accès |
| GET | `/auth/me` | — | 200 | Identité + profil de l'utilisateur connecté |

### Doctor (collection : `/doctors`, élément : `/doctors/<id>`)

| Méthode | URL | Statut succès | Accès |
|---|---|---|---|
| GET | `/doctors` | 200 | public — pagination + filtre `specialty` + tri |
| GET | `/doctors/<id>` | 200 | public |
| PATCH | `/doctors/<id>` | 200 | médecin propriétaire ou admin |
| GET | `/doctors/<id>/slots` | 200 | public — disponibilités (filtre `is_available`, `date`) |

*Écart au CRUD standard* : pas de `POST /doctors` ni `DELETE /doctors/<id>` exposés
directement — un `Doctor` est créé uniquement via `/auth/register` (il n'existe pas de
médecin sans compte utilisateur), et la suppression d'un praticien est un cas
sensible (historique médical) volontairement hors périmètre du projet.

### Patient (collection : `/patients`, élément implicite : `me`)

| Méthode | URL | Statut succès | Accès |
|---|---|---|---|
| GET | `/patients/me` | 200 | patient connecté |
| PATCH | `/patients/me` | 200 | patient connecté |
| GET | `/patients/me/appointments` | 200 | patient connecté — historique paginé |

*Écart au CRUD standard* : pas de liste publique des patients (donnée sensible), pas
de `GET /patients/<id>` générique — on n'expose que "moi-même", sauf pour un admin
(`GET /patients/<id>` réservé au rôle `admin`, ajouté pour l'administration).

### Slot (collection : `/slots`, élément : `/slots/<id>`)

| Méthode | URL | Statut succès | Accès |
|---|---|---|---|
| POST | `/slots` | 201 | médecin connecté (crée un créneau pour lui-même) |
| GET | `/slots` | 200 | public — pagination, filtre `doctor_id`, `is_available`, `date`, tri `start_time` |
| GET | `/slots/<id>` | 200 | public |
| PATCH | `/slots/<id>` | 200 | médecin propriétaire |
| DELETE | `/slots/<id>` | 204 | médecin propriétaire — refusé (409) si déjà réservé |

### Appointment (collection : `/appointments`, élément : `/appointments/<id>`)

| Méthode | URL | Statut succès | Accès |
|---|---|---|---|
| POST | `/appointments` | 201 | patient connecté — `{slot_id, reason}` |
| GET | `/appointments` | 200 | patient (ses rdv) / médecin (rdv de ses créneaux) / admin (tous) — pagination, filtre `status` |
| GET | `/appointments/<id>` | 200 | patient propriétaire, médecin du créneau, ou admin |
| PATCH | `/appointments/<id>/cancel` | 200 | patient propriétaire ou médecin du créneau |

*Écart au CRUD standard* : l'annulation n'est pas un `DELETE` mais un `PATCH .../cancel`
qui change `status` à `cancelled` — on conserve l'historique du rendez-vous (traçabilité
médicale) au lieu de le supprimer physiquement.

### Divers

| Méthode | URL | Statut succès | Accès |
|---|---|---|---|
| GET | `/health` | 200 | public — vérifie la connexion DB |
| GET | `/docs/` | 200 | public en dev — Swagger UI |

---

## Question 3 — Les trois codes d'erreur les plus fréquents

| Code | Situation métier concrète dans le sujet D |
|---|---|
| **404** | `GET /doctors/999` sur un médecin inexistant, ou `GET /appointments/42` alors que le rendez-vous n'existe pas / n'appartient pas à l'appelant (on renvoie 404 plutôt que 403 pour ne pas révéler l'existence de la ressource à un tiers). |
| **409** | `POST /appointments` avec un `slot_id` dont `is_available = false` : le créneau est déjà réservé par quelqu'un d'autre — conflit d'état, pas une erreur de saisie. |
| **422** | `POST /slots` avec `end_time <= start_time`, ou une durée hors de l'intervalle [15, 120] minutes, ou `PATCH /appointments/<id>/cancel` demandé à moins de 24h du rendez-vous : la requête est syntaxiquement valide mais viole une règle métier. |

Deux autres codes complètent le tableau : **401** (jeton absent ou invalide sur une
route protégée) et **403** (un patient qui tente de consulter le rendez-vous d'un
autre patient, ou un utilisateur `patient` qui tente `POST /slots`).

---

## Question 4 — Schémas JSON génériques

### Réponse d'erreur unique (toute l'API)

```json
{
  "error": {
    "code": "SLOT_ALREADY_BOOKED",
    "message": "Ce créneau est déjà réservé.",
    "status": 409,
    "details": {}
  }
}
```

- `code` : identifiant stable en `SCREAMING_SNAKE_CASE`, utilisable par un client pour
  brancher sa logique (ne dépend pas de la langue du `message`).
- `message` : phrase lisible par un humain, en français.
- `status` : dupliqué du code HTTP, pratique quand le corps est loggé séparément de
  l'en-tête.
- `details` : objet libre — pour les 422 de validation, contient les erreurs par champ,
  ex. `{"end_time": ["doit être postérieur à start_time"]}`.

### Réponse de collection paginée

```json
{
  "data": [
    { "id": 1, "doctor_id": 3, "start_time": "2026-09-01T09:00:00", "end_time": "2026-09-01T09:30:00", "is_available": true }
  ],
  "pagination": {
    "page": 1,
    "per_page": 20,
    "total_items": 57,
    "total_pages": 3,
    "has_next": true,
    "has_prev": false
  }
}
```

---

## Question 5 — Modèle de données

```
User (id, email UNIQUE, password_hash, role[patient|doctor|admin], created_at)
  1───1  Doctor  (id, user_id FK UNIQUE, name, specialty, email)
  1───1  Patient (id, user_id FK UNIQUE, name, email, date_of_birth)

Doctor (1) ───< (N) Slot (id, doctor_id FK, start_time, end_time, is_available)

Slot (1) ───(0..1) Appointment
Patient (1) ───< (N) Appointment (id, patient_id FK, slot_id FK UNIQUE, reason, status, created_at)
```

- `User 1–1 Doctor` / `User 1–1 Patient` : un compte a *soit* un profil médecin,
  *soit* un profil patient (l'admin n'a ni l'un ni l'autre). Relation chargée en
  **eager (`lazy="joined"`)** : à chaque requête authentifiée on a besoin du profil
  pour appliquer les règles d'accès (propriétaire du créneau, du rendez-vous...) — le
  charger en lazy forcerait une requête SQL supplémentaire sur *presque toutes* les
  routes protégées.
- `Doctor 1–N Slot` : chargée en **lazy (`lazy="select"`/dynamic)** — la liste des
  créneaux d'un médecin est volumineuse et rarement nécessaire quand on manipule
  juste le profil du médecin ; elle est récupérée via son propre endpoint paginé.
- `Slot 1–0..1 Appointment` : `Appointment.slot_id` est **UNIQUE**, ce qui matérialise
  en base la règle "un créneau ne peut être réservé qu'une fois" (contrainte, pas
  seulement vérification applicative).
- `Appointment.slot` et `Appointment.patient` : chargées en **eager (`lazy="joined"`)**
  — la liste des rendez-vous d'un médecin doit systématiquement afficher les infos du
  patient et du créneau ; les charger en lazy provoquerait un problème N+1 sur
  `GET /appointments`.
- `Patient 1–N Appointment` : chargée en **lazy dynamic** — l'historique d'un patient
  est paginé et filtré (`/patients/me/appointments`), donc on veut un `Query` et non
  une liste chargée entièrement en mémoire.
