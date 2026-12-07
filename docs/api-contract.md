POST /auth/register       → inscription
POST /auth/login          → retourne {token, role}
GET  /market/assets       → liste des actifs
GET  /market/assets/{sym}/history?period=1mo
POST /orders              → passer un ordre
GET  /orders              → historique
DELETE /orders/{id}       → annuler
GET  /portfolio           → solde + positions + perf
GET  /portfolio/history   → historique journalier de la valorisation du portefeuille
GET  /risk/var            → indicateurs de risque
GET  /ai/predict/{sym}    → prédiction + SHAP
POST /stress/run          → lancer un scénario
GET  /admin/users         → admin

## Gamification

GET  /gamification/lecons/{parcours}       → liste des leçons (DEBUTANT/INTERMEDIAIRE/EXPERT)
GET  /gamification/lecon/{lecon_id}        → détail d'une leçon avec étapes (réponses masquées); ajoute boss:bool et seuil:int
POST /gamification/lecon/{lecon_id}/verifier → vérifier une réponse à une étape (sans effet de bord) {etape:int, reponse:any} → {correct, correction, explication}
POST /gamification/lecons/{lecon_id}/complete → terminer une leçon (réponses optionnelles); seuil 66 % (boss 75 %)
GET  /gamification/badges                  → statut des 3 badges
POST /gamification/badges/{code}/claim     → réclamer un badge
GET  /gamification/progress                → progression complète + parcours_courant (= niveau utilisateur)
GET  /gamification/leaderboard             → classement XP top 20
GET  /gamification/apports                 → 6 paliers de capital avec éligibilité
POST /gamification/apports/redeem?code=X  → réclamer un palier
POST /gamification/quiz/init               → initialiser le quiz
POST /gamification/quiz/submit             → soumettre les réponses du quiz

### Types d'étapes de leçon

| type      | Champs publics (GET)                              | Champs masqués         |
|-----------|---------------------------------------------------|------------------------|
| carte     | titre, texte, exemple?, kai?, visuel?              | —                      |
| qcm       | enonce, options[4], visuel?                       | bonne_reponse, explication |
| vrai_faux | enonce                                            | bonne_reponse, explication |
| calcul    | enonce, unite, tolerance, indice                  | bonne_reponse, explication |
| ordonner  | enonce, elements[]                                | ordre_correct, explication |
| associer  | enonce, gauches[], droites[] (mélangés)           | paires[], explication  |
| scenario  | contexte, enonce, options[4]                      | bonne_reponse, explication |

Couverture pédagogique :
- DÉBUTANT : actions, familles d'actifs, ordres marché/limite/frais 0,1 %, stop-loss, take-profit, règle 20 %
- INTERMÉDIAIRE : MM20/MM50 golden cross, RSI/MACD/Bollinger, diversification HHI, Random Forest + SHAP
- EXPERT : VaR 95 %, ratio de Sharpe, drawdown maximal, stress bancaire (solvabilité/NPL et banques conventionnelles/participatives), prime pure/commerciale, ratio S/P, provision et SHAP
- Les 12 leçons gardent 4 leçons par parcours; les identifiants, ordres, titres et récompenses XP sont stables.
- Une leçon standard contient 8 à 10 étapes, avec une question après chaque carte de concept. La leçon d'ordre 4 de chaque parcours est une Épreuve : introduction de deux lignes puis 8 questions.
- Les données visuelles ont la forme `{ "kind": "chandeliers" | "courbe" | "barres", "data": ... }` et ne contiennent aucune réponse.

## GET /portfolio/history

Endpoint authentifié. Paramètres facultatifs :

- `period` : période minimale demandée au service de marché (`1d`, `5d`, `1mo`,
  `3mo`, `6mo`, `1y`, `2y`, `5y`, `max`), par défaut `1mo`.
- `start_date` et `end_date` : filtres inclusifs au format `YYYY-MM-DD`.
  La période de marché est élargie si nécessaire pour couvrir la plage. Une
  date de début postérieure à la date de fin, une date de fin future ou une
  plage supérieure à 30 ans est rejetée avec HTTP 400.

La réponse contient `period`, `count` et `points`. Chaque point fournit la date,
le solde, la valeur des positions, la valeur totale, la plus-value totale, la
performance en pourcentage et le nombre de positions ouvertes. Les points
historiques sont reconstruits à partir des seules transactions exécutées
(quantités, prix d'exécution et frais) et des clôtures historiques retournées
par le service de marché. Les dates de week-end et les prix manquants ne sont
pas inventés; si le service de marché échoue, l'erreur est renvoyée sans
remplacer un cours historique par le prix moyen.

Quand la période inclut aujourd'hui et que nous sommes un jour ouvré, le dernier
point est la valorisation courante calculée comme `GET /portfolio`, avec les
mêmes cotations et règles de repli.

---

## GET /gamification/lecon/{lecon_id}

Endpoint authentifié. Renvoie 8 à 10 étapes; les Épreuves contiennent une introduction et 8 questions.

- **Accès** : 403 si le parcours dépasse le niveau utilisateur; 400 si la leçon
  précédente du même parcours n'est pas terminée. Le verrouillage séquentiel
  commence à l'ordre 1 de chaque parcours. Un niveau supérieur peut réviser les
  parcours précédents; un administrateur contourne ces règles.
- **Chemin singulier** `/lecon/` pour éviter le conflit avec `/lecons/{parcours}`.
- Les bonnes réponses, associations, ordres attendus et explications sont
  **absents** de GET. Pour `associer`, les deux colonnes sont retournées
  séparément et mélangées.

Réponse : `LeconDetailResponse` — id, parcours, ordre, titre, description,
xp_reward, statut, boss, seuil, date_completion, etapes.

Les cartes exposent `titre`, `texte` (50 mots maximum), `exemple?`, `kai?`
(repère « Dans Kairo ») et `visuel?`. Les questions exposent uniquement les
champs nécessaires à la réponse; les QCM peuvent inclure un visuel SVG.

---

## POST /gamification/lecon/{lecon_id}/verifier

Body : `{ "etape": 0, "reponse": ... }`, avec index d'étape commençant à zéro.
Vérifie uniquement la question indiquée, sans modifier la progression. Renvoie
`{ "correct": bool, "correction": ..., "explication": ... }`. Les cartes ne sont
pas vérifiables (HTTP 400); les règles de niveau et de prérequis sont les mêmes
que pour GET la leçon. Les calculs acceptent la virgule ou le point décimal.

---

## POST /gamification/lecons/{lecon_id}/complete

Body optionnel : `{ "reponses": { "<index_etape>": <réponse> } }`. Les réponses
sont indexées par les indices des étapes, et leur forme dépend du type :
index d'option pour `qcm`/`scenario`, booléen pour `vrai_faux`, nombre ou chaîne
numérique pour `calcul`, liste d'indices pour `ordonner`, liste de paires
`{ "gauche": ..., "droite": ... }` pour `associer`.

**Sans body** : comportement historique conservé — récompense XP complète,
aucun score ni explication retournés.

**Avec body** :
- Le serveur recalcule le score pour toutes les étapes questionnables, quel que
  soit leur type. Les étapes absentes du dictionnaire comptent comme incorrectes.
- Le seuil standard est **66 %**; pour une Épreuve, il est de **75 %**. En
  dessous → HTTP 400 avec le score et le seuil requis.
- `xp_gagne = round(xp_reward × (0.5 + 0.5 × score/total))`.
- Pour une Épreuve complétée avec réponses, le résultat de cette formule est
  multiplié par 2.
- La réponse ajoute `score`, `total` et `explications` (liste de
  `{enonce, bonne_reponse, explication}` — les bonnes réponses sont ici révélées).

---

## GET /gamification/apports

Endpoint authentifié. Renvoie les 6 paliers sans modifier le solde.

Chaque palier : `{ code, libelle, montant, reclame, eligible, detail }`.

- `eligible = true` si la condition est remplie **et** le palier n'a pas encore
  été réclamé.
- `detail` est une chaîne explicative (ex. `"4/4 leçons DEBUTANT terminées"`).

---

## GET /gamification/progress — champs supplémentaires

La réponse inclut désormais :

| Champ | Type | Description |
|---|---|---|
| `prenom` | string | Premier mot du nom de l'utilisateur |
| `niveau` | string | Niveau courant (DEBUTANT / INTERMEDIAIRE / EXPERT) |
| `xp_debut_rang` | int | XP du seuil de départ du rang actuel |
| `xp_rang_suivant` | int\|null | XP nécessaire pour atteindre le rang suivant (null au rang max) |
| `rang_suivant` | string\|null | Libellé du rang suivant (null au rang max) |