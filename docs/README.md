# Kairo

Plateforme d'investissement pédagogique : simulateur de salle de marché avec intelligence artificielle, stress testing bancaire et module d'actuariat.

Projet Informatique Finance (PIF), année universitaire 2026-2027.

Équipe : Malek Dhaouadi, Amira Belhay, Koussay Ben Attia, Selim Borgi, Sinda Essaadi

Aucune transaction réelle n'est effectuée : tout l'argent est virtuel et les cotations sont différées.

---

## Ce que fait Kairo

**Trading**
- 25 actifs : indices, actions françaises et américaines, devises, matières premières, obligations, ETF
- Ordres au marché et ordres limites, avec confirmation en cas de transaction risquée (plus de 20 % du solde)
- Stop-loss et take-profit, historique des ordres, export CSV

**Portefeuille et risque**
- Capital virtuel de 100 000 €, positions ouvertes et fermées, plus-values, évolution dans le temps
- Volatilité, VaR 95 % et 99 %, ratio de Sharpe, drawdown maximal, concentration (HHI)

**Analyse et IA**
- Graphiques en chandeliers avec moyennes mobiles, Bollinger, RSI et MACD
- Prédiction de tendance (Random Forest) expliquée par SHAP, en version locale et globale

**Stress testing bancaire**
- 2 banques (conventionnelle et participative), 4 scénarios économiques
- Résultats avant/après, pertes estimées, comparaison des deux banques, explications SHAP

**Assurance et actuariat**
- Simulateur de prime interactif, contrats, sinistres, rentabilité (ratio S/P), provisionnement
- Probabilité et sévérité des sinistres par Machine Learning, expliquées par SHAP

**Administration**
- Gestion des utilisateurs et des rôles, statistiques globales, journal d'activité

**Sécurité**
- Mots de passe hachés avec bcrypt, authentification JWT, rôles vérifiés sur chaque route, traçabilité des actions importantes

---

## Technologies

- Backend : Python 3.11, FastAPI, SQLAlchemy 2.0, Pydantic v2, PostgreSQL 16
- IA : scikit-learn, SHAP, pandas, numpy
- Données de marché : yfinance
- Frontend : React (Vite), React Router, Axios, Recharts, lightweight-charts
- Déploiement : Docker Compose (base de données et API)
- Tests : pytest (64 tests)

---

## Installation

Prérequis : Docker Desktop et Node.js 20 ou plus récent.

**1. Récupérer le projet**

```
git clone <url-du-depot>
cd <nom-du-depot>
```

**2. Configurer le backend**

Créer le fichier `backend/.env` :

```
DATABASE_URL=postgresql://<utilisateur>:<mot_de_passe>@db:5432/<base>
SECRET_KEY=<une-longue-chaine-aleatoire>
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

Les valeurs de l'utilisateur, du mot de passe et de la base doivent être celles de `docker-compose.yml`.

**3. Lancer le backend**

```
docker compose up --build
```

L'API est disponible sur http://localhost:8000 et sa documentation interactive sur http://localhost:8000/docs. Au premier démarrage, les actifs, les banques, les scénarios et trois assurés de démonstration sont créés automatiquement.

**4. Lancer le frontend**

Dans un second terminal :

```
cd frontend
npm install
npm run dev
```

L'application est disponible sur http://localhost:5173. Le fichier `frontend/.env.example` indique la variable `VITE_API_URL` (par défaut http://localhost:8000).

**5. Préchauffer le cache de marché (recommandé avant une démonstration)**

```
docker compose exec api python -m scripts.warm_cache
```

Cette commande enregistre en base l'historique des 25 actifs. Les graphiques restent alors disponibles si Yahoo Finance ne répond pas.

---

## Utilisation

1. Créer un compte depuis la page d'inscription : un portefeuille de 100 000 € est créé automatiquement.
2. Explorer les marchés, ouvrir un actif et passer un ordre.
3. Suivre le portefeuille, le risque, les prédictions, les stress tests et l'assurance depuis le menu.

**Créer un administrateur**

Les nouveaux comptes sont des utilisateurs simples. Pour promouvoir un compte :

```
docker compose exec db psql -U <utilisateur> -d <base> -c "UPDATE utilisateur SET role='ADMINISTRATEUR' WHERE email='votre@email.com';"
```

**Assurés de démonstration** : Alice Martin (28 ans), Bob Durand (22 ans) et Claire Petit (55 ans). Comparer Bob et Alice en assurance auto montre l'effet de l'âge sur la prime.

---

## Tests

```
docker compose exec api pytest -v
```

Les tests couvrent l'authentification, les ordres, le portefeuille, le risque, l'assurance, l'administration et le moteur de trading.

---

## Structure du dépôt

```
.
├── backend/        API FastAPI (models, schemas, services, routers, tests)
├── frontend/       application React
├── docs/           documentation du projet (cahier des charges, UML, base de données, contrat d'API)
├── docker-compose.yml
└── README.md
```

La documentation détaillée se trouve dans [docs/](docs/README.md).

---

## Limites assumées

- Les cotations viennent de Yahoo Finance via yfinance et sont différées de quelques minutes.
- Les actions américaines sont cotées en dollars alors que le portefeuille est en euros : aucune conversion de change n'est appliquée (simplification de la simulation).
- Les données du stress testing et de l'assurance sont synthétiques, générées à partir de coefficients de sensibilité documentés. Les résultats sont pédagogiques et n'ont aucune valeur réglementaire.
- L'accuracy du modèle de prédiction est mesurée sur l'échantillon d'entraînement, pas sur des données indépendantes. Les prédictions ne constituent pas un conseil financier.
- Les ordres limites et les protections (stop-loss, take-profit) sont vérifiés à la demande de l'utilisateur, pas par une tâche automatique.
- Le CORS est ouvert et le jeton JWT est stocké dans le navigateur : acceptable pour une démonstration, à durcir en production.

## Perspectives

Analyse de sentiment des actualités, backtesting de stratégies, agent de trading, modules de formation et quiz, classement des utilisateurs, comparaison de plusieurs modèles pour le stress testing.