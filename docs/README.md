# Documentation du projet : Simulateur de salle de marché

Projet Informatique Finance (PIF), année universitaire 2026-2027

Équipe : Malek Dhaouadi, Amira Belhay, Koussay Ben Attia, Selim Borgi, Sinda Essaadi

Ce dossier regroupe les documents du projet : cadrage, conception, base de données et contrat d'API.

---

## Contenu du dossier

```
docs/
├── README.md                      ce fichier
├── reformulation_sujet.md         cahier des charges reformulé
├── backlog.md                     backlog (user stories)
├── besoins_non_fonctionnels.md    besoins non fonctionnels
├── api-contract.md                contrat d'API
├── UML/                           diagrammes de conception
└── bd/                            modèle logique de la base de données
```

- **Cahier des charges** : contexte, acteurs, périmètre retenu, hypothèses, choix techniques, planning et risques.
- **Backlog** : user stories regroupées par epics et classées par priorité (Must, Should, Could, Won't).
- **Besoins non fonctionnels** : sécurité, traçabilité, performance, fiabilité, ergonomie, maintenabilité, déploiement.
- **Contrat d'API** : description des échanges entre le frontend et le backend.
- **UML** : diagrammes de conception du système.
- **bd** : modèle logique des données.

---

## Technologies utilisées

- Backend : Python 3.11, FastAPI, SQLAlchemy, PostgreSQL, JWT et bcrypt
- IA : scikit-learn (Random Forest) et SHAP pour l'explicabilité
- Données de marché : yfinance
- Tests : pytest (30 tests sur l'authentification, les ordres, le portefeuille et le risque)
- Déploiement : Docker Compose (base de données et API)
- Gestion de projet : Git, GitHub Projects

---

## Lancer le backend

Depuis la racine du dépôt :

```
docker compose up --build
docker compose exec api pytest -v
```

L'API est ensuite disponible sur http://localhost:8000, avec la documentation interactive sur http://localhost:8000/docs.