# Backlog du produit

Projet : Simulateur de salle de marché
Équipe : Malek Dhaouadi, Amira Belhay, Koussay Ben Attia, Selim Borgi, Sinda Essaadi

Format : En tant que [acteur], je veux [action] afin de [but].
Priorités : Must (obligatoire), Should (important), Could (si le temps le permet), Won't (hors périmètre).

---

## Epic 1 : Authentification et comptes

**US-01 (Must)** En tant qu'utilisateur, je veux créer un compte afin d'accéder à la plateforme.
- Critère : inscription avec email et mot de passe, email unique.

**US-02 (Must)** En tant qu'utilisateur, je veux me connecter et me déconnecter afin de sécuriser mon espace.
- Critère : connexion refusée avec de mauvais identifiants, session sécurisée.

**US-03 (Must)** En tant qu'administrateur, je veux gérer les rôles afin de contrôler les accès.
- Critère : les pages d'administration sont inaccessibles aux utilisateurs simples.

---

## Epic 2 : Données de marché

**US-04 (Must)** En tant qu'utilisateur, je veux consulter la liste des actifs (actions, devises, matières premières, obligations) afin de choisir où investir.
- Critère : liste avec prix actuel et variation du jour.

**US-05 (Must)** En tant qu'utilisateur, je veux voir le graphique d'un actif afin d'analyser son évolution.
- Critère : courbe et chandeliers, choix de la période.

**US-06 (Should)** En tant qu'utilisateur, je veux voir des indicateurs techniques (moyennes mobiles, RSI, MACD, Bollinger) afin d'appuyer mes décisions.
- Critère : indicateurs affichables sur le graphique.

**US-07 (Could)** En tant qu'utilisateur, je veux consulter les actualités financières afin de suivre le contexte du marché.

---

## Epic 3 : Trading

**US-08 (Must)** En tant qu'utilisateur, je veux passer un ordre d'achat ou de vente au marché afin de simuler une transaction.
- Critère : exécution au dernier prix disponible, refus si fonds ou titres insuffisants.

**US-09 (Should)** En tant qu'utilisateur, je veux passer un ordre limite afin de choisir mon prix d'exécution.
- Critère : l'ordre reste en attente jusqu'à ce que le prix soit atteint.

**US-10 (Must)** En tant qu'utilisateur, je veux annuler un ordre en attente afin de corriger mes décisions.

**US-11 (Must)** En tant qu'utilisateur, je veux consulter l'historique de mes transactions afin de suivre mon activité.
- Critère : liste filtrable par date et par actif.

---

## Epic 4 : Portefeuille

**US-12 (Must)** En tant qu'utilisateur, je veux avoir un portefeuille virtuel avec un capital de départ afin de m'entraîner sans risque réel.
- Critère : capital initial de 5 000 € virtuels.

**US-13 (Must)** En tant qu'utilisateur, je veux voir mes positions ouvertes et fermées afin de suivre mes investissements.

**US-14 (Must)** En tant qu'utilisateur, je veux voir la performance de mon portefeuille afin d'évaluer mes résultats.
- Critère : gain/perte global et par position, évolution dans le temps.

**US-15 (Must)** En tant qu'utilisateur, je veux un tableau de bord personnalisé afin d'avoir une vue d'ensemble.

---

## Epic 5 : Gestion du risque

**US-16 (Must)** En tant qu'utilisateur, je veux être averti avant une transaction risquée afin d'éviter une mauvaise décision.
- Critère : alerte si la position dépasse un pourcentage défini du capital.

**US-17 (Must)** En tant qu'utilisateur, je veux définir un stop-loss et un take-profit afin de limiter mes pertes et sécuriser mes gains.
- Critère : la position se ferme automatiquement quand le seuil est atteint.

**US-18 (Must)** En tant qu'utilisateur, je veux voir des indicateurs de risque (volatilité, VaR) afin de mesurer le risque de mon portefeuille.

**US-19 (Should)** En tant qu'utilisateur, je veux voir le drawdown maximal, le ratio de Sharpe et un indicateur de diversification afin d'avoir une analyse plus complète.

---

## Epic 6 : Analyse et backtesting

**US-20 (Should)** En tant qu'utilisateur professionnel, je veux tester une stratégie sur l'historique afin de juger sa performance.
- Critère : au moins 2 stratégies disponibles (par exemple croisement de moyennes mobiles, RSI).

**US-21 (Could)** En tant qu'utilisateur professionnel, je veux comparer plusieurs stratégies afin de choisir la meilleure.

**US-22 (Could)** En tant qu'utilisateur, je veux voir des ratios fondamentaux (PER, capitalisation, dividende) afin de compléter mon analyse.

---

## Epic 7 : Intelligence artificielle et XAI

**US-23 (Should)** En tant qu'utilisateur, je veux voir une prédiction de tendance pour un actif afin de m'aider à décider.
- Critère : prédiction affichée avec un indicateur de confiance.

**US-24 (Should)** En tant qu'utilisateur, je veux comprendre pourquoi le modèle fait cette prédiction afin de lui faire confiance.
- Critère : graphique SHAP des variables les plus influentes et du sens de leur contribution.

**US-25 (Could)** En tant qu'utilisateur, je veux voir le sentiment des actualités sur un actif afin d'enrichir mon analyse.

**US-26 (Could)** En tant qu'utilisateur, je veux recevoir des recommandations pour mon portefeuille afin de l'optimiser.

---

## Epic 8 : Stress testing bancaire

**US-27 (Should)** En tant qu'utilisateur professionnel, je veux choisir un scénario de stress (hausse des taux, récession, baisse des marchés, hausse du défaut) afin de tester une banque.

**US-28 (Should)** En tant qu'utilisateur professionnel, je veux appliquer un scénario à une banque conventionnelle et à une banque non conventionnelle afin de comparer leur résistance.

**US-29 (Should)** En tant qu'utilisateur professionnel, je veux voir les indicateurs avant et après le choc (solvabilité, créances douteuses, rentabilité, pertes estimées) afin de mesurer l'impact.
- Critère : graphiques et tableaux avant/après, comparaison entre scénarios et entre types de banques.

**US-30 (Should)** En tant qu'utilisateur professionnel, je veux comprendre quels facteurs expliquent la vulnérabilité d'une banque afin d'interpréter les résultats.
- Critère : explication par variables (SHAP) pour chaque scénario.

**US-31 (Could)** En tant qu'utilisateur professionnel, je veux combiner plusieurs chocs afin de simuler une crise plus réaliste.

---

## Epic 9 : Administration

**US-32 (Must)** En tant qu'administrateur, je veux gérer les comptes utilisateurs afin de contrôler la plateforme.
- Critère : créer, désactiver, supprimer, changer le rôle.

**US-33 (Must)** En tant qu'administrateur, je veux voir les statistiques globales afin de superviser la plateforme.
- Critère : nombre d'utilisateurs, nombre d'ordres, activité récente.

**US-34 (Should)** En tant qu'administrateur, je veux gérer les scénarios de stress test afin de les mettre à jour.

**US-35 (Should)** En tant qu'administrateur, je veux gérer les données de marché et les paramètres de simulation afin de garder la plateforme à jour.

**US-36 (Could)** En tant qu'administrateur, je veux gérer les modèles d'IA utilisés afin de les remplacer ou les relancer.

---

## Epic 10 : Formation (si le temps le permet)

**US-37 (Could)** En tant que débutant, je veux suivre des modules de formation afin d'apprendre les bases du trading.

**US-38 (Could)** En tant que débutant, je veux passer des quiz afin de vérifier mes connaissances.

**US-47 (Should)** En tant qu'utilisateur, je veux progresser à travers des leçons pédagogiques variées (cartes, QCM, vrai/faux, calcul, ordonner, associer, scénario) afin d'apprendre efficacement par la pratique.
- Critère : 12 leçons, 4 par parcours, 8 à 10 étapes chacune; au moins 4 types d'étape par parcours, une question après chaque carte de concept et réponses masquées en lecture.
- Critère : contenu cohérent avec le capital de départ de 5 000 €, frais de 0,1 %, avertissement de risque à 20 %, protections stop-loss/take-profit, VaR 95 %, SHAP et calcul actuariel de prime pure.

**US-48 (Should)** En tant qu'utilisateur, je veux vérifier ma réponse à une étape sans valider la leçon afin d'avoir un retour immédiat.
- Critère : POST /gamification/lecon/{id}/verifier retourne correct, correction, explication sans effet de bord.

**US-49 (Should)** En tant qu'utilisateur, je veux que les leçons boss (Épreuve) exigent 75 % de réussite afin de valider mes acquis sérieusement.
- Critère : leçon ordre=4, boss=true, seuil=75, introduction de deux lignes, 8 questions et XP calculée selon la formule de score puis multipliée par 2.

**US-50 (Could)** En tant qu'utilisateur Intermédiaire, je veux pouvoir réviser le parcours Débutant sans être bloqué, et commencer mon parcours Intermédiaire directement.
- Critère : sequential locking par parcours uniquement; un INTERMEDIAIRE accède à la leçon 5 sans prérequis Débutant.
- Critère : un utilisateur DEBUTANT reçoit 403 pour une leçon INTERMEDIAIRE; un INTERMEDIAIRE peut réviser les leçons Débutant.

**US-44 (Should)** En tant qu'utilisateur, je veux soumettre mes réponses à la fin d'une leçon afin de valider mes acquis et recevoir des explications.
- Critère : score recalculé sur toutes les questions; minimum 66 % (75 % pour boss), HTTP 400 sous le seuil; XP proportionnel au score et explications révélées.

**US-45 (Should)** En tant qu'utilisateur, je veux voir la liste des paliers de capital avec leur statut d'éligibilité afin de savoir ce qu'il me reste à accomplir.
- Critère : `GET /gamification/apports` retourne les 6 paliers avec `eligible`, `reclame` et `detail` sans créditer le solde.

**US-46 (Could)** En tant qu'utilisateur, je veux voir mon prénom, mon niveau, mon rang actuel et les XP nécessaires au rang suivant dans ma progression afin de me fixer un objectif clair.
- Critère : `GET /gamification/progress` retourne `prenom`, `niveau`, `xp_debut_rang`, `xp_rang_suivant`, `rang_suivant`.

---

## Hors périmètre (Won't)

- **US-39** Module d'actuariat (calcul de primes, probabilité de sinistre, provisionnement).
- **US-40** Agent de trading autonome.
- **US-41** Concours et défis entre utilisateurs.
- **US-42** Données de marché tick par tick en temps réel.

Ces points seront cités comme perspectives d'évolution dans le rapport.