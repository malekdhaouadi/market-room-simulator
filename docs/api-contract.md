POST /auth/register       → inscription
POST /auth/login          → retourne {token, role}
GET  /market/assets       → liste des actifs
GET  /market/assets/{sym}/history?period=1mo
POST /orders              → passer un ordre
GET  /orders              → historique
DELETE /orders/{id}       → annuler
GET  /portfolio           → solde + positions + perf
GET  /risk/var            → indicateurs de risque
GET  /ai/predict/{sym}    → prédiction + SHAP
POST /stress/run          → lancer un scénario
GET  /admin/users         → admin