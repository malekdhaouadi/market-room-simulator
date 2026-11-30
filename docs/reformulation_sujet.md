# Reformulation du sujet : Simulateur de salle de marché

Projet Informatique Finance (PIF), année universitaire 2026-2027

Équipe : Malek Dhaouadi, Amira Belhay, Koussay Ben Attia, Selim Borgi, Sinda Essaadi

---

## 1. Contexte et objectif

Le client est un expert financier. Il veut un simulateur de salle de marché pour ses collaborateurs et ses clients, qu'ils soient débutants ou traders confirmés. L'idée est de pouvoir s'entraîner au trading sans risquer d'argent réel, d'analyser les marchés, de gérer un portefeuille et de mesurer les risques liés à chaque décision.

Le cahier des charges ajoute une partie intelligence artificielle : prédiction de tendances, analyse de sentiment, stress testing de banques, et explicabilité des modèles (XAI).

Le cahier des charges est très large et précise lui-même qu'il peut être ajusté. Notre objectif est donc de réaliser une application web qui fonctionne vraiment, avec un cœur de trading virtuel (ordres, portefeuille, risque) et deux modules d'IA : une prédiction explicable et un stress testing bancaire. On a choisi un périmètre réaliste pour 5 personnes.

---

## 2. Acteurs

| Acteur | Rôle |
|---|---|
| Utilisateur débutant | Découvre le trading : consulte les marchés, passe des ordres virtuels, suit son portefeuille, lit les explications des modèles |
| Utilisateur professionnel | Fait la même chose, avec en plus les outils avancés : indicateurs de risque, backtesting, stress tests |
| Administrateur | Gère les comptes, les rôles, les scénarios de stress test, les modèles, les données et les statistiques globales |
| Service de données de marché (acteur externe) | API qui fournit les cotations, l'historique des prix et les actualités financières |

---

## 3. Ce que le système doit faire

### 3.1 Interface et tableau de bord
- Une interface web claire, avec un tableau de bord propre à chaque utilisateur.
- Affichage du portefeuille, des positions ouvertes et fermées, de la performance et des indicateurs de risque.
- Graphiques des cours (courbes, chandeliers) et des performances.
- Un espace pour consulter les résultats des modèles d'IA.

### 3.2 Trading et investissement
- Passer des ordres d'achat et de vente virtuels (au minimum ordres au marché et ordres limites) sur des actions, des devises, des matières premières et des obligations, selon les données disponibles.
- Simuler l'exécution des ordres au dernier prix de marché disponible.
- Suivre les positions, les transactions et l'historique.
- Gérer un portefeuille virtuel avec un capital de départ fixe (par exemple 100 000 unités virtuelles).

### 3.3 Gestion du risque
- Évaluer le risque avant chaque transaction : taille de la position par rapport au capital, exposition, alerte si un seuil est dépassé.
- Calculer des indicateurs : volatilité, Value at Risk (VaR), drawdown maximal, ratio de Sharpe, concentration du portefeuille.
- Proposer des mécanismes de protection : stop-loss, take-profit, limite d'exposition, indicateur de diversification.

### 3.4 Analyse financière
- Analyse technique : moyennes mobiles, RSI, MACD, bandes de Bollinger.
- Analyse fondamentale : ratios de base (PER, capitalisation, dividende) quand la source de données les fournit.
- Backtesting de stratégies simples sur l'historique, avec comparaison de leurs performances.

### 3.5 Intelligence artificielle
- Prédiction de tendance : un modèle de Machine Learning (Random Forest, XGBoost ou LSTM) qui prédit la direction ou le rendement d'un actif.
- Analyse de sentiment : classification des actualités financières, utilisable comme variable d'entrée du modèle de prédiction.
- XAI : explications locales et globales avec SHAP, pour voir quelles variables ont le plus pesé et dans quel sens.

### 3.6 Stress testing bancaire
- Scénarios : hausse des taux, récession, baisse des marchés, hausse du chômage, hausse du taux de défaut, chocs combinés.
- Application à deux types de banques, conventionnelles et non conventionnelles (islamiques ou participatives), en tenant compte de leurs différences, par exemple l'absence d'intérêt et le partage des pertes et profits pour les secondes.
- Modèles de ML qui estiment l'impact des scénarios sur des indicateurs comme le ratio de solvabilité, le taux de créances douteuses, la rentabilité et les pertes estimées.
- Résultats présentés avant/après stress, entre scénarios, et entre les deux types de banques.
- Explication des résultats par XAI : pourquoi telle banque est plus vulnérable, quels facteurs pèsent le plus.

### 3.7 Sécurité et confidentialité
- Authentification sécurisée, gestion des rôles et des autorisations.
- Chiffrement des données sensibles (mots de passe hachés, communications en HTTPS).
- Traçabilité des opérations importantes (journal des actions).

### 3.8 Administration
- Gestion des utilisateurs, des scénarios, des données de marché, des modèles d'IA et des paramètres de simulation.
- Consultation des statistiques globales de la plateforme.

---

## 4. Périmètre retenu

On ne peut pas tout faire à 5 dans le temps imparti. On a donc classé les fonctionnalités par priorité (méthode MoSCoW).

**Obligatoire (Must)**
- Authentification et rôles (utilisateur / administrateur)
- Données de marché via API et graphiques
- Ordres d'achat et de vente simulés, historique des transactions
- Portefeuille virtuel, positions ouvertes et fermées, performance
- Gestion du risque : évaluation avant transaction, stop-loss, take-profit, VaR, volatilité
- Tableau de bord utilisateur
- Administration de base (comptes, statistiques)

**Important (Should)**
- Prédiction de tendance avec explication SHAP
- Stress testing sur 2 banques (1 conventionnelle, 1 non conventionnelle) avec 3 à 4 scénarios
- Indicateurs techniques et backtesting d'au moins 2 stratégies
- Visualisation des explications XAI

**Si le temps le permet (Could)**
- Analyse de sentiment des actualités
- Modules de formation et quiz
- Comparaison plus poussée entre stratégies

**Hors périmètre (Won't), cité comme perspectives dans le rapport**
- Module d'actuariat
- Agent de trading autonome
- Concours et défis entre utilisateurs
- Données réellement temps réel (tick par tick)

---

## 5. Hypothèses et contraintes

- Les données de marché viennent d'une API gratuite (yfinance ou Alpha Vantage). Les cotations peuvent avoir quelques minutes de retard, ce qu'on considère comme suffisant pour une simulation.
- Si les données obligataires gratuites sont insuffisantes, on utilisera des indices ou des ETF obligataires.
- Le stress testing repose sur un jeu de données simplifié, construit à partir de rapports publics de banques ou de données synthétiques documentées. Les résultats sont pédagogiques et ne remplacent pas un stress test réglementaire.
- Tout l'argent est virtuel, aucune transaction réelle n'est faite.
- L'équipe est en mobilité et travaille à distance. Le projet sera validé en une seule fois.
- Le dépôt final est prévu à la mi-décembre.

---

## 6. Choix techniques (à confirmer en équipe)

| Couche | Choix envisagé |
|---|---|
| Langage principal | Python |
| Backend / API | FastAPI (ou Django) |
| Frontend | React (ou Streamlit si on veut aller plus vite) |
| Base de données | PostgreSQL |
| IA / ML | scikit-learn, XGBoost, PyTorch ou TensorFlow si LSTM, SHAP |
| Sentiment | modèle pré-entraîné type FinBERT (Hugging Face) |
| Architecture | Couches / MVC, API REST |
| Gestion de projet | GitHub Projects, diagramme de Gantt, une branche par fonctionnalité |
| Déploiement | Docker, hébergement type Render ou Railway |

---

## 7. Répartition des rôles

Les domaines à couvrir sont : backend et base de données, frontend et graphiques, IA (prédiction, sentiment, SHAP), stress testing et administration, puis UML, rapport, Gantt et coordination Git.

Chacun fait ses propres commits et rédige une partie du rapport.

---

## 8. Livrables

- **Application et démo** : un scénario de démonstration d'environ 10 minutes.
- **Rapport** : plan cohérent, orthographe relue.
- **Génie logiciel / UML** : cahier des charges et backlog, besoins non fonctionnels, acteurs, cas d'utilisation, diagrammes d'activité globale et de séquence système, diagramme d'activité, séquence objet, classes de conception, états-transitions, rapport d'activité, Gantt, Git.
- **Base de données** : modèle logique, architecture (MVC ou couches), écrans et fonctionnalités, déploiement.

---

## 9. Planning prévisionnel

| Période | Objectif |
|---|---|
| Jours 1 à 3 | Reformulation, backlog, UML de base, choix techniques, dépôt Git |
| Jours 4 à 9 | Développement en parallèle (trading, base de données, IA, stress test) |
| Jours 10 à 12 | Intégration, tests, déploiement |
| Jours 13 et 14 | Rapport final, répétition de la démo, vérification de la grille d'évaluation |

---

## 10. Risques

| Risque | Conséquence | Ce qu'on fait pour l'éviter |
|---|---|---|
| Périmètre trop ambitieux | Application inachevée | MVP strict, le reste en perspectives |
| Limites de l'API gratuite (quotas, données manquantes) | Données indisponibles | Cache en base, jeu de données historique de secours |
| Peu de données bancaires exploitables | Modèles peu fiables | Données publiques simplifiées ou synthétiques, bien documentées |
| Travail à distance | Désynchronisation de l'équipe | Point court tous les 1 à 2 jours, GitHub Projects, pull requests |
| Intégration de l'IA trop tardive | Retard pour la démo | API claire entre `backend` et `ml`, intégration dès la moitié du planning |