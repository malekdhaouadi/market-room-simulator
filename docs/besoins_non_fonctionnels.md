# Besoins non fonctionnels

Projet : Simulateur de salle de marché

---

## Sécurité

- BNF-01 : les mots de passe sont stockés hachés (bcrypt ou argon2), jamais en clair.
- BNF-02 : l'authentification utilise des jetons (JWT) ou des sessions sécurisées avec expiration.
- BNF-03 : toutes les communications passent par HTTPS.
- BNF-04 : chaque route vérifie le rôle de l'utilisateur (utilisateur ou administrateur).
- BNF-05 : les clés d'API et les secrets sont dans des variables d'environnement, jamais dans le dépôt Git.
- BNF-06 : les entrées utilisateur sont validées pour éviter les injections SQL et les attaques XSS.

## Traçabilité

- BNF-07 : les actions importantes (connexion, ordre, modification de compte, changement de scénario) sont enregistrées dans un journal avec la date et l'utilisateur.
- BNF-08 : l'historique des transactions ne peut pas être modifié par l'utilisateur.

## Performance

- BNF-09 : une page standard s'affiche en moins de 3 secondes.
- BNF-10 : l'exécution d'un ordre prend moins de 2 secondes.
- BNF-11 : les données de marché sont mises en cache pour limiter les appels à l'API externe.
- BNF-12 : un scénario de stress test s'exécute en moins de 30 secondes.

## Fiabilité et disponibilité

- BNF-13 : si l'API de marché est indisponible, l'application affiche les dernières données en cache et prévient l'utilisateur.
- BNF-14 : un ordre n'est jamais exécuté deux fois et le solde reste cohérent (transactions de base de données).
- BNF-15 : les sauvegardes de la base de données sont possibles via un script.

## Ergonomie

- BNF-16 : l'interface est claire et utilisable par un débutant sans formation.
- BNF-17 : l'application est utilisable sur ordinateur et lisible sur tablette.
- BNF-18 : les messages d'erreur sont compréhensibles.
- BNF-19 : les graphiques sont lisibles et les couleurs sont cohérentes.

## Explicabilité de l'IA

- BNF-20 : chaque prédiction affichée est accompagnée de son explication (SHAP).
- BNF-21 : l'application indique clairement que les prédictions sont pédagogiques et ne constituent pas un conseil financier.

## Maintenabilité

- BNF-22 : le code suit une architecture en couches (présentation, logique métier, accès aux données).
- BNF-23 : le code est versionné avec Git, une branche par fonctionnalité, avec pull requests.
- BNF-24 : une documentation d'installation (README) permet de lancer le projet en quelques commandes.
- BNF-25 : les fonctions critiques (calcul du portefeuille, exécution des ordres, VaR) sont couvertes par des tests unitaires.

## Portabilité et déploiement

- BNF-26 : l'application est conteneurisée avec Docker.
- BNF-27 : l'application est déployable sur un hébergeur cloud gratuit ou sur une machine locale.