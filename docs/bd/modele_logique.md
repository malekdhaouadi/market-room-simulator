# Modèle logique de données

Notation : PK = clé primaire, FK = clé étrangère, UQ = unique, # = clé étrangère.

---

## Authentification et audit

**utilisateur** (id PK, nom, email UQ, mot_de_passe_hash, role, actif, niveau, date_creation)
- role : UTILISATEUR ou ADMINISTRATEUR
- niveau : DEBUTANT ou PROFESSIONNEL

**journal_audit** (id PK, #utilisateur_id, action, details, date)
- utilisateur_id peut être NULL (ex. tentative de connexion échouée)

---

## Marché

**actif** (id PK, symbole UQ, nom, type)
- type : ACTION, DEVISE, MATIERE_PREMIERE, OBLIGATION

**donnee_marche** (id PK, #actif_id, date, ouverture, haut, bas, cloture, volume)
- contrainte d'unicité sur (actif_id, date)
- sert de cache pour l'API externe

---

## Trading et portefeuille

**portefeuille** (id PK, #utilisateur_id UQ, capital_initial, solde)
- relation 1-1 avec utilisateur

**ordre** (id PK, #portefeuille_id, #actif_id, sens, type, quantite, prix_limite, statut, date_creation)
- sens : ACHAT ou VENTE
- type : MARCHE ou LIMITE
- statut : EN_ATTENTE, EXECUTE, REJETE, ANNULE
- prix_limite est NULL pour un ordre au marché

**transaction_ordre** (id PK, #ordre_id UQ, prix_execution, quantite, frais, date)
- un ordre a 0 ou 1 transaction

**position** (id PK, #portefeuille_id, #actif_id, quantite, prix_moyen, stop_loss, take_profit, ouverte, date_ouverture, date_fermeture)
- stop_loss, take_profit et date_fermeture peuvent être NULL

---

## Intelligence artificielle

**prediction** (id PK, #actif_id, direction, confiance, modele, date)
- direction : HAUSSE ou BAISSE

**explication** (id PK, #prediction_id, #resultat_stress_id, variable, contribution)
- une explication appartient soit à une prédiction, soit à un résultat de stress test
- un des deux champs est NULL, l'autre est renseigné (contrainte CHECK)
- contribution : valeur SHAP, positive ou négative

---

## Stress testing

**banque** (id PK, nom, type, total_actifs, ratio_solvabilite, taux_npl, rentabilite, ratio_liquidite)
- type : CONVENTIONNELLE ou NON_CONVENTIONNELLE
- les colonnes d'indicateurs remplacent le Map du diagramme de classes

**scenario_stress** (id PK, nom, description, variation_taux, variation_chomage, variation_defaut, variation_marche)

**resultat_stress** (id PK, #banque_id, #scenario_id, #utilisateur_id, ratio_avant, ratio_apres, npl_avant, npl_apres, pertes_estimees, date)

---

## Relations (cardinalités)

- utilisateur 1 --- 1 portefeuille
- utilisateur 1 --- 0..* journal_audit
- utilisateur 1 --- 0..* resultat_stress
- portefeuille 1 --- 0..* ordre
- portefeuille 1 --- 0..* position
- actif 1 --- 0..* ordre
- actif 1 --- 0..* position
- actif 1 --- 0..* donnee_marche
- actif 1 --- 0..* prediction
- ordre 1 --- 0..1 transaction_ordre
- prediction 1 --- 0..* explication
- banque 1 --- 0..* resultat_stress
- scenario_stress 1 --- 0..* resultat_stress
- resultat_stress 1 --- 0..* explication

## Contraintes importantes

- portefeuille.solde >= 0
- ordre.quantite > 0
- ordre.prix_limite obligatoire si type = LIMITE
- position : une seule position ouverte par couple (portefeuille, actif)
- toutes les opérations d'exécution d'un ordre (ordre, transaction, position, solde) se font dans une seule transaction de base de données
- index sur donnee_marche(actif_id, date) et ordre(portefeuille_id, statut)