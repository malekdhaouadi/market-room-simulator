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