# Reformulation du sujet : Simulateur de Salle de Marché

**Projet** : Projet Informatique Finance (PIF), Année universitaire 2026-2027
**Équipe** : Malek Dhaouadi, Amira Belhay, Koussay Ben Attia, Selim Borgi, Sinda Essaadi
**Version** : 1.0
**Statut** : à valider par l'équipe et l'encadrant

---

## 1. Contexte et objectif

Un expert financier souhaite disposer d'un simulateur de salle de marché destiné à ses collaborateurs et à ses clients, qu'ils soient traders débutants ou professionnels. La plateforme doit permettre de pratiquer le trading dans un environnement virtuel sans risque financier réel, d'analyser les marchés, de gérer un portefeuille et d'évaluer les risques.

Le cahier des charges ajoute une dimension d'intelligence artificielle : prédiction de tendances, analyse de sentiments, stress testing de banques et explicabilité des modèles (XAI).

**Objectif de notre projet** : concevoir et réaliser une application web fonctionnelle qui couvre le cœur du simulateur (trading virtuel, portefeuille, gestion du risque) et intègre des modules d'IA explicable ainsi qu'un module de stress testing bancaire, dans un périmètre réaliste pour une équipe de 5 personnes.

---

## 2. Acteurs du système

| Acteur | Description | Principales actions |
|---|---|---|
| **Utilisateur débutant** | Personne qui découvre le trading | Consulter les marchés, passer des ordres virtuels, suivre son portefeuille, consulter les explications des modèles d'IA |
| **Utilisateur professionnel** | Trader expérimenté | Mêmes actions, plus utilisation des outils avancés (indicateurs de risque, backtesting, stress tests) |
| **Administrateur** | Gestionnaire de la plateforme | Gérer les comptes et rôles, les scénarios de stress test, les modèles et données, consulter les statistiques globales |
| **Service de données de marché (acteur externe)** | API tierce de cotations et d'actualités | Fournir les prix historiques/quasi temps réel et les actualités financières |

---

## 3. Reformulation des exigences

Le cahier des charges est volontairement large. Nous le reformulons en blocs fonctionnels précis.

### 3.1 Interface et tableau de bord
- Interface web claire, avec un tableau de bord personnalisé par utilisateur.
- Affichage du portefeuille, des positions ouvertes et fermées, de la performance et des indicateurs de risque.
- Visualisation graphique des cours (chandeliers/courbes) et des performances.
- Espace de consultation des résultats des modèles d'IA.

### 3.2 Trading et investissement
- Passage d'ordres virtuels d'achat et de vente (au minimum ordres au marché et ordres limites) sur des actions, devises, matières premières et obligations (selon disponibilité des données).
- Simulation de l'exécution des ordres au prix de marché disponible.
- Suivi des positions, des transactions et de l'historique.
- Gestion d'un portefeuille virtuel avec capital initial fixé (par exemple 100 000 unités monétaires virtuelles).

### 3.3 Gestion du risque
- Évaluation du risque avant chaque transaction (taille de la position par rapport au capital, exposition, avertissement si seuil dépassé).
- Indicateurs de risque : volatilité, Value at Risk (VaR), drawdown maximal, ratio de Sharpe, concentration du portefeuille.
- Mécanismes de protection : stop-loss, take-profit, limite d'exposition, indicateur de diversification.

### 3.4 Analyse financière
- Analyse technique : moyennes mobiles, RSI, MACD, bandes de Bollinger.
- Analyse fondamentale : ratios de base (PER, capitalisation, dividendes) lorsque la source de données les fournit.
- Backtesting de stratégies simples sur données historiques et comparaison de leurs performances.

### 3.5 Intelligence artificielle
- **Prédiction de tendance** : modèle de Machine Learning (ex. Random Forest, XGBoost ou LSTM) prédisant la direction ou le rendement d'un actif.
- **Analyse de sentiment** : classification du sentiment d'actualités financières, intégrable comme variable du modèle de prédiction.
- **Explicabilité (XAI)** : explications locales et globales avec SHAP (variables les plus influentes, sens de leur contribution).

### 3.6 AI Stress Testing bancaire
- Définition de scénarios de stress : hausse des taux, récession, baisse des marchés, hausse du chômage, hausse du taux de défaut, chocs combinés.
- Application à deux catégories de banques : **conventionnelles** et **non conventionnelles (islamiques/participatives)**, en tenant compte de leurs spécificités (par exemple absence d'intérêt et partage des pertes et profits pour les secondes).
- Modèles ML estimant l'impact des scénarios sur des indicateurs (ratio de solvabilité, NPL, rentabilité, pertes estimées).
- Résultats : comparaison avant/après stress, entre scénarios et entre types de banques.
- Explication des résultats par XAI (pourquoi une banque est plus vulnérable, quels facteurs pèsent le plus).

### 3.7 Sécurité et confidentialité
- Authentification sécurisée, gestion des rôles et autorisations, chiffrement des données sensibles, traçabilité des opérations importantes.

### 3.8 Administration
- Gestion des utilisateurs, des scénarios, des données de marché, des modèles d'IA et des paramètres de simulation.
- Consultation des statistiques globales de la plateforme.

---

## 4. Périmètre retenu

Compte tenu d'une équipe de 5 personnes et du délai de dépôt (mi-décembre), nous classons les fonctionnalités par priorité (méthode MoSCoW).

### 4.1 Must have (obligatoire)
- Authentification, gestion des rôles (utilisateur / administrateur)
- Données de marché via API et graphiques
- Ordres d'achat/vente simulés, historique des transactions
- Portefeuille virtuel, positions ouvertes/fermées, performance
- Gestion du risque : évaluation avant transaction, stop-loss, take-profit, VaR, volatilité
- Tableau de bord utilisateur
- Administration de base (comptes, statistiques)

### 4.2 Should have (important)
- Modèle de prédiction de tendance avec explication SHAP
- Module de stress testing sur 2 banques (1 conventionnelle, 1 non conventionnelle), 3 à 4 scénarios
- Indicateurs techniques et backtesting simple d'au moins 2 stratégies
- Visualisation des explications XAI

### 4.3 Could have (si le temps le permet)
- Analyse de sentiment des actualités
- Modules de formation et quiz
- Comparaison avancée entre plusieurs stratégies

### 4.4 Won't have (hors périmètre, présenté comme perspectives)
- Module d'actuariat
- Agent intelligent de trading autonome
- Concours et défis entre utilisateurs
- Exécution sur données de marché réellement temps réel (tick par tick)

---

## 5. Hypothèses et contraintes

- **Données de marché** : récupérées via une API gratuite (par exemple yfinance ou Alpha Vantage). Les cotations peuvent être différées de quelques minutes, ce que nous assimilons à du « temps réel » pour la simulation.
- **Obligations** : si les données gratuites sont insuffisantes, elles sont représentées par des indices ou ETF obligataires.
- **Stress testing** : réalisé sur un jeu de données simplifié construit à partir de rapports publics de banques (ou de données synthétiques documentées). Les résultats sont pédagogiques et ne constituent pas une évaluation réglementaire.
- **Argent virtuel** : aucune transaction réelle n'est effectuée.
- **Équipe** : 5 membres en mobilité, travail à distance, validation du projet en une seule session.
- **Délai** : dépôt prévu à la mi-décembre.

---

## 6. Choix techniques proposés (à valider en équipe)

| Couche | Technologie proposée |
|---|---|
| Langage principal | Python |
| Backend / API | FastAPI (ou Django) |
| Frontend | React (ou Streamlit pour un développement plus rapide) |
| Base de données | PostgreSQL |
| IA / ML | scikit-learn, XGBoost, PyTorch ou TensorFlow (si LSTM), SHAP |
| Sentiment | modèle pré-entraîné type FinBERT (Hugging Face) |
| Architecture | Architecture en couches / MVC, API REST |
| Gestion de projet | GitHub Projects, Gantt, branches par fonctionnalité |
| Déploiement | Docker + hébergement (Render, Railway ou équivalent) |

---

## 7. Répartition des rôles

| Membre | Rôle principal | Rôle secondaire |
|---|---|---|
| Malek Dhaouadi | À définir | À définir |
| Amira Belhay | À définir | À définir |
| Koussay Ben Attia | À définir | À définir |
| Selim Borgi | À définir | À définir |
| Sinda Essaadi | À définir | À définir |

Domaines à couvrir : backend et base de données ; frontend et graphiques ; IA (prédiction, sentiment, SHAP) ; stress testing et administration ; UML, rapport, Gantt et coordination Git.

Chaque membre contribue au dépôt Git (commits personnels) et à une partie du rapport.

---

## 8. Livrables attendus

| Livrable | Contenu |
|---|---|
| Application / démo | Scénario de démonstration d'environ 10 minutes |
| Rapport | Plan cohérent, orthographe vérifiée |
| Génie logiciel / UML | Cahier des charges et backlog, besoins non fonctionnels, acteurs, cas d'utilisation, activité globale et séquences système, activité, séquence objet, classes de conception, états-transitions, rapport d'activité, Gantt, Git |
| Base de données | Modèle logique, architecture (MVC / couches), écrans et fonctionnalités, déploiement |

---

## 9. Planning prévisionnel

| Période | Objectif |
|---|---|
| Jours 1-3 | Reformulation, backlog, UML de base, choix techniques, mise en place du dépôt |
| Jours 4-9 | Développement en parallèle (trading, BD, IA, stress test) |
| Jours 10-12 | Intégration, tests, déploiement |
| Jours 13-14 | Rapport final, répétition de la démo, vérification de la grille d'évaluation |

---

## 10. Risques identifiés

| Risque | Impact | Mesure |
|---|---|---|
| Périmètre trop ambitieux | Application inachevée | MVP strict, fonctionnalités Could/Won't en perspectives |
| Limites de l'API gratuite (quotas, données manquantes) | Données indisponibles | Mise en cache en base, jeu de données historique de secours |
| Données bancaires insuffisantes pour le stress test | Modèles peu fiables | Données publiques simplifiées ou synthétiques, documentées |
| Travail à distance, pas de suivi en séance | Désynchronisation | Point court tous les 1-2 jours, GitHub Projects, pull requests |
| Intégration tardive IA / application | Retard à la démo | API claire entre `backend` et `ml`, intégration dès la moitié du planning |