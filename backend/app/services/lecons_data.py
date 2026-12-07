"""Financial learning content: four lessons per level, including one boss."""

from __future__ import annotations


def _q(enonce, options, bonne_reponse, explication, visuel=None):
    step = {
        "type": "qcm",
        "enonce": enonce,
        "options": options,
        "bonne_reponse": bonne_reponse,
        "explication": explication,
    }
    if visuel is not None:
        step["visuel"] = visuel
    return step


def _vf(enonce, bonne_reponse, explication):
    return {
        "type": "vrai_faux",
        "enonce": enonce,
        "bonne_reponse": bonne_reponse,
        "explication": explication,
    }


def _calc(enonce, unite, bonne_reponse, tolerance, indice, explication):
    return {
        "type": "calcul",
        "enonce": enonce,
        "unite": unite,
        "bonne_reponse": bonne_reponse,
        "tolerance": tolerance,
        "indice": indice,
        "explication": explication,
    }


def _card(titre, texte, exemple=None, kai=None, visuel=None):
    step = {"type": "carte", "titre": titre, "texte": texte}
    if exemple is not None:
        step["exemple"] = exemple
    if kai is not None:
        step["kai"] = kai
    if visuel is not None:
        step["visuel"] = visuel
    return step


def _ord(enonce, elements, ordre_correct, explication):
    return {
        "type": "ordonner",
        "enonce": enonce,
        "elements": elements,
        "ordre_correct": ordre_correct,
        "explication": explication,
    }


def _assoc(enonce, paires, explication):
    return {"type": "associer", "enonce": enonce, "paires": paires, "explication": explication}


def _scen(contexte, enonce, options, bonne_reponse, explication):
    return {
        "type": "scenario",
        "contexte": contexte,
        "enonce": enonce,
        "options": options,
        "bonne_reponse": bonne_reponse,
        "explication": explication,
    }


def _lesson(
    lesson_id,
    parcours,
    ordre,
    titre,
    description,
    xp_reward,
    hook,
    concepts,
    recap,
):
    steps = [_card("Accroche", hook)]
    for concept, question in concepts:
        steps.extend((concept, question))
    steps.append(_card("À retenir", recap))
    return {
        "id": lesson_id,
        "parcours": parcours,
        "ordre": ordre,
        "titre": titre,
        "description": description,
        "xp_reward": xp_reward,
        "boss": False,
        "seuil": 66,
        "etapes": steps,
    }


def _boss(lesson_id, parcours, titre, description, xp_reward, intro, questions):
    return {
        "id": lesson_id,
        "parcours": parcours,
        "ordre": 4,
        "titre": titre,
        "description": description,
        "xp_reward": xp_reward,
        "boss": True,
        "seuil": 75,
        "etapes": [_card("Épreuve", intro), *questions],
    }


LECONS = [
    _lesson(
        1, "DEBUTANT", 1, "Qu'est-ce qu'une action ?",
        "Comprendre la propriété, les dividendes et le gain ou la perte.", 10,
        "Lina place une partie de ses 5 000 € virtuels en actions. Le cours monte, puis baisse : que possède-t-elle et comment mesurer son résultat ?",
        [
            (
                _card(
                    "Une action représente une propriété",
                    "Une action est une fraction du capital d'une société. Son cours fluctue ; un dividende éventuel dépend des résultats et d'une décision de distribution.",
                    kai="Dans Kairo : ouvre Marchés pour consulter une action.",
                ),
                _q(
                    "Que détient l'actionnaire ?",
                    ["Une créance à coupon fixe", "Une part du capital", "Un dépôt garanti", "Un contrat de change"],
                    1,
                    "Une action donne une part de propriété. La dette à coupon correspond plutôt à une obligation.",
                ),
            ),
            (
                _card(
                    "Gain, dividende et frais",
                    "Le résultat net combine la variation du cours et les dividendes encaissés, puis retranche les frais de chaque transaction.",
                    exemple="10 actions : achat à 50 €, vente à 55 €, dividende de 0,80 € par action. Frais Kairo : 0,1 % à l'achat et à la vente.",
                    kai="Dans Kairo : compare tes résultats dans Portefeuille.",
                ),
                _calc(
                    "Avec l'exemple : calcule le gain net, dividendes inclus et frais déduits.",
                    "€", 56.95, 0.02,
                    "(55 − 50) × 10 + 0,80 × 10 − (500 × 0,001) − (550 × 0,001)",
                    "Le gain de cours est 50 €, les dividendes 8 € et les frais 1,05 € : 56,95 € nets.",
                ),
            ),
            (
                _card(
                    "Familles et échelle de risque",
                    "Actions, obligations, devises, matières premières et ETF ont des moteurs différents. En général, un rendement espéré plus élevé s'accompagne d'un risque accru, sans garantie.",
                    kai="Dans Kairo : filtre les familles d'actifs dans Marchés.",
                ),
                _assoc(
                    "Associe chaque actif à sa famille.",
                    [
                        {"gauche": "Action", "droite": "Part de capital"},
                        {"gauche": "Obligation", "droite": "Titre de dette"},
                        {"gauche": "EUR/USD", "droite": "Paire de devises"},
                        {"gauche": "Or", "droite": "Matière première"},
                    ],
                    "Action = capital ; obligation = dette ; EUR/USD = devises ; or = matière première.",
                ),
            ),
            (
                _card(
                    "Lire une bougie",
                    "Une bougie montre ouverture, clôture, plus haut et plus bas. Son corps relie ouverture et clôture ; ses mèches montrent l'étendue observée.",
                    kai="Dans Kairo : passe en chandeliers sur le graphique d'un actif.",
                ),
                _q(
                    "La bougie ci-dessous clôture-t-elle au-dessus de son ouverture ?",
                    ["Oui", "Non", "Impossible : le plus bas manque", "Impossible : le volume manque"],
                    0,
                    "La clôture vaut 105 et l'ouverture 100. Le corps est haussier ; les mèches indiquent 95 à 108.",
                    visuel={
                        "kind": "chandeliers",
                        "data": [{"open": 100, "high": 108, "low": 95, "close": 105}],
                    },
                ),
            ),
        ],
        "- Une action représente une part d'entreprise.\n- Bougie : ouverture, clôture, plus haut, plus bas.\n- Compare rendement espéré et risque.",
    ),
    _lesson(
        2, "DEBUTANT", 2, "Acheter et vendre un titre",
        "Choisir un type d'ordre et calculer les frais.", 10,
        "Le cours bouge pendant que tu réfléchis. Tu veux acheter sans dépasser ton prix, ou agir tout de suite : quel ordre convient ?",
        [
            (
                _card(
                    "Ordre au marché",
                    "Il cherche une exécution immédiate au meilleur prix disponible. L'exécution est prioritaire, mais le prix exact n'est pas garanti.",
                    kai="Dans Kairo : sélectionne Marché dans le panneau d'ordre.",
                ),
                _q(
                    "Que garantit surtout un ordre au marché ?",
                    ["Le prix affiché", "L'exécution, si le marché peut servir l'ordre", "Zéro frais", "Un gain positif"],
                    1,
                    "Il privilégie l'exécution, pas le prix. Confondre rapidité et prix garanti est une erreur fréquente.",
                ),
            ),
            (
                _card(
                    "Ordre limite",
                    "À l'achat, tu fixes un prix maximal ; à la vente, un minimum. L'ordre peut rester en attente ou ne jamais s'exécuter.",
                    exemple="Achat limite à 48 € : il ne s'exécute pas à 50 €.",
                    kai="Dans Kairo : suis tes ordres en attente dans Trading.",
                ),
                _vf(
                    "Un achat limite à 48 € s'exécute automatiquement si le cours reste à 50 €.",
                    False,
                    "Le prix n'a pas atteint la limite d'achat. Une limite protège le prix, mais ne garantit pas l'exécution.",
                ),
            ),
            (
                _card(
                    "Frais de transaction",
                    "Dans Kairo, les frais sont de 0,1 % du montant, à l'achat comme à la vente. Ils diminuent le résultat net.",
                    exemple="Achat de 20 titres à 752 € : montant 15 040 €, frais 15,04 €.",
                    kai="Dans Kairo : vérifie les frais avant de confirmer l'ordre.",
                ),
                _calc(
                    "Tu achètes 20 titres à 752 €. Calcule les frais d'achat à 0,1 %.",
                    "€", 15.04, 0.01,
                    "20 × 752 × 0,001",
                    "20 × 752 = 15 040 € ; 0,1 % de ce montant vaut 15,04 €.",
                ),
            ),
        ],
        "- Marché : exécution prioritaire, prix variable.\n- Limite : prix encadré, exécution incertaine.\n- Les frais de 0,1 % s'appliquent à chaque transaction.",
    ),
    _lesson(
        3, "DEBUTANT", 3, "Le stop-loss expliqué simplement",
        "Comprendre les protections et l'avertissement de risque.", 15,
        "Tu achètes un titre et ne peux pas surveiller le cours toute la journée. Quels outils peuvent encadrer ta perte et ton objectif ?",
        [
            (
                _card(
                    "Stop-loss : seuil de sortie",
                    "Un stop-loss demande la fermeture de la position si le cours atteint un seuil de baisse. Il aide à encadrer le risque, sans garantir le prix final.",
                    kai="Dans Kairo : configure un stop-loss depuis Portefeuille.",
                ),
                _q(
                    "Le cours franchit ton stop-loss. Que faut-il retenir ?",
                    ["La perte est impossible", "La sortie est déclenchée, mais le prix peut varier", "Le titre est racheté", "Les frais disparaissent"],
                    1,
                    "Le stop déclenche une sortie ; un écart de prix peut exister. Ce n'est pas une assurance de prix.",
                ),
            ),
            (
                _card(
                    "Take-profit : objectif de sortie",
                    "Un take-profit vise à fermer une position lorsque le cours atteint un objectif. Il organise une sortie, sans garantir qu'un marché peu liquide servira exactement ce prix.",
                    exemple="Achat à 100 €, objectif à 110 € : gain brut visé de 10 € par titre.",
                    kai="Dans Kairo : ajoute un take-profit aux protections de la position.",
                ),
                _calc(
                    "Tu achètes 5 titres à 100 € et les vends à 110 €. Quel est le gain brut ?",
                    "€", 50.0, 0.01,
                    "(110 − 100) × 5",
                    "La hausse est de 10 € par titre ; 5 titres donnent 50 € avant frais.",
                ),
            ),
            (
                _card(
                    "Avertissement de risque à 20 %",
                    "Kairo affiche un avertissement si le montant d'une transaction dépasse 20 % du solde disponible. C'est un signal de prudence, pas un plafond automatique.",
                    exemple="Avec 5 000 € disponibles, 20 % représentent 1 000 €.",
                    kai="Dans Kairo : l'avertissement apparaît à la confirmation d'un ordre.",
                ),
                _calc(
                    "Avec 5 000 € de solde, un ordre total de 1 250 € représente quel pourcentage du solde ?",
                    "%", 25.0, 0.1,
                    "1 250 / 5 000 × 100",
                    "1 250 / 5 000 = 0,25, soit 25 %. L'avertissement de 20 % s'affiche.",
                ),
            ),
        ],
        "- Le stop-loss encadre une perte potentielle.\n- Le take-profit fixe un objectif de sortie.\n- L'avertissement Kairo à 20 % ne bloque pas l'ordre.",
    ),
    _boss(
        4, "DEBUTANT", "Quiz : les bases du trading", "Épreuve de fin de parcours.", 40,
        "Huit questions mélangent actions, ordres et protections.\nSeuil de réussite : 75 %. Chaque réponse compte.",
        [
            _q("Une action représente :", ["Une dette à taux fixe", "Une part de propriété", "Un dépôt garanti", "Une devise"], 1,
               "Une action est une part du capital ; un coupon fixe est associé à certaines obligations."),
            _vf("Le dividende d'une action est garanti chaque année.", False,
                "Le dividende dépend de la société et de sa décision de distribution."),
            _calc("Achat 10 titres à 50 €, vente à 55 €, sans dividendes ni frais : gain brut ?", "€", 50.0, 0.01,
                  "(55 − 50) × 10", "Le gain brut est de 5 € par titre, donc 50 €."),
            _q("Un ordre au marché privilégie :", ["Le prix exact", "L'exécution au meilleur prix disponible", "L'absence de frais", "Une vente obligatoire"], 1,
               "Le prix n'est pas garanti ; l'ordre cherche d'abord une exécution."),
            _vf("Un ordre limite peut rester sans exécution.", True,
                "Si le cours n'atteint pas le prix limite, l'ordre peut rester en attente."),
            _calc("Frais Kairo sur une transaction de 2 000 € à 0,1 % ?", "€", 2.0, 0.01,
                  "2 000 × 0,001", "0,1 % de 2 000 € vaut 2 € pour cette transaction."),
            _scen("Solde disponible : 5 000 €. Ordre : 1 250 €.",
                  "Kairo affiche-t-il l'avertissement indicatif de 20 % ?",
                  ["Non, le plafond est 50 %", "Oui, car l'ordre vaut 25 % du solde", "Non, les ordres limites sont exclus", "Oui, l'ordre sera automatiquement refusé"],
                  1, "1 250 / 5 000 = 25 %, au-dessus du seuil d'avertissement. L'alerte ne refuse pas l'ordre."),
            _ord(
                "Ordonne les valeurs pour lire une bougie.",
                ["Clôture", "Plus haut", "Ouverture", "Plus bas"],
                [1, 2, 0, 3],
                "Les champs décrivent des rôles différents : ouverture et clôture forment le corps, plus haut et plus bas délimitent les mèches.",
            ),
        ],
    ),
    _lesson(
        5, "INTERMEDIAIRE", 1, "Support et résistance",
        "Lire une tendance, des moyennes mobiles et des zones de prix.", 15,
        "Le cours de BNP rebondit plusieurs fois près de 60 €, puis franchit 65 €. Comment lire ces niveaux sans les prendre pour des certitudes ?",
        [
            (
                _card(
                    "Tendance et sommets",
                    "Une tendance haussière se caractérise souvent par des sommets et creux successifs plus élevés. Un seul mouvement ne suffit pas à confirmer une tendance.",
                    kai="Dans Kairo : observe le graphique de l'actif dans Marchés.",
                ),
                _q(
                    "Quel indice est le plus cohérent avec une tendance haussière ?",
                    ["Sommets et creux de plus en plus bas", "Sommets et creux de plus en plus hauts", "Cours toujours égal", "Une bougie isolée"],
                    1,
                    "La succession de sommets et creux ascendants est un indice, pas une garantie de hausse future.",
                    visuel={
                        "kind": "courbe",
                        "data": {
                            "cours": [98, 100, 99, 102, 101, 105],
                            "mm20": [99, 99.5, 100, 100.5, 101, 102],
                            "mm50": [99, 99.2, 99.4, 99.6, 99.8, 100],
                        },
                    },
                ),
            ),
            (
                _card(
                    "Support et résistance",
                    "Un support est une zone où la baisse a déjà ralenti ; une résistance, une zone où la hausse a buté. Ce sont des repères, pas des barrières certaines.",
                    kai="Dans Kairo : repère les zones répétées sur le graphique.",
                ),
                _scen(
                    "Une action bute plusieurs fois près de 65 €, puis clôture nettement au-dessus.",
                    "Quelle lecture est prudente ?",
                    ["La résistance peut devenir un support, à confirmer", "Le cours ne peut plus baisser", "Le signal garantit un gain", "La zone n'a plus d'intérêt"],
                    0,
                    "Une résistance franchie peut devenir support, mais une cassure peut échouer ; elle n'assure pas un gain.",
                ),
            ),
            (
                _card(
                    "MM20 et MM50",
                    "La MM20 lisse environ 20 clôtures et réagit plus vite que la MM50. Un croisement MM20 au-dessus de MM50 est appelé golden cross, mais reste un signal retardé.",
                    exemple="MM20 à 102 et MM50 à 99 : l'écart est de 3 points.",
                    kai="Dans Kairo : active MM20 et MM50 sur un graphique D1.",
                ),
                _calc(
                    "MM20 vaut 102 et MM50 vaut 99. De combien de points la MM20 est-elle au-dessus ?",
                    "points", 3.0, 0.01,
                    "102 − 99",
                    "102 − 99 = 3 points. Le croisement ne prédit pas avec certitude la suite.",
                ),
            ),
        ],
        "- Les tendances se lisent sur plusieurs sommets et creux.\n- Support et résistance sont des zones, non des garanties.\n- Un croisement mobile est retardé et doit être contextualisé.",
    ),
    _lesson(
        6, "INTERMEDIAIRE", 2, "Moyennes mobiles et RSI",
        "Interpréter RSI, MACD et bandes de Bollinger.", 15,
        "Le RSI d'une action atteint 76 tandis que le cours touche une bande de Bollinger. Cela indique-t-il à coup sûr un retournement ?",
        [
            (
                _card(
                    "RSI : zones 30 et 70",
                    "Le RSI varie de 0 à 100. Sous 30, on parle souvent de survente ; au-dessus de 70, de surachat. Ces zones ne donnent pas seules un ordre d'achat ou de vente.",
                    kai="Dans Kairo : affiche RSI dans les indicateurs du graphique.",
                ),
                _calc(
                    "Un RSI vaut 76. De combien de points dépasse-t-il le repère de surachat à 70 ?",
                    "points", 6.0, 0.01,
                    "76 − 70",
                    "76 − 70 = 6 points. Cela signale une zone de surachat, pas un retournement certain.",
                ),
            ),
            (
                _card(
                    "MACD et ligne signal",
                    "Le MACD compare des moyennes mobiles exponentielles. Son croisement au-dessus de la ligne signal peut indiquer un momentum haussier ; il peut aussi produire de faux signaux.",
                    kai="Dans Kairo : compare MACD et ligne signal dans Marchés.",
                ),
                _vf(
                    "Un croisement haussier du MACD garantit une hausse future.",
                    False,
                    "Le MACD résume des cours passés. Un croisement peut échouer et n'est pas une garantie.",
                ),
            ),
            (
                _card(
                    "Bandes de Bollinger",
                    "Les bandes entourent une moyenne et s'élargissent avec la volatilité. Toucher une bande peut signaler un mouvement marqué, pas forcément un retournement.",
                    kai="Dans Kairo : active les bandes de Bollinger sur le graphique.",
                ),
                _q(
                    "Le cours touche la bande supérieure de Bollinger. Quelle conclusion est juste ?",
                    ["Une vente est obligatoire", "Le cours est forcément surévalué", "C'est un signal à interpréter avec le contexte", "La volatilité est nulle"],
                    2,
                    "La bande décrit une position relative au récent mouvement ; elle ne suffit pas à décider seule.",
                    visuel={
                        "kind": "courbe",
                        "data": {
                            "cours": [98, 100, 101, 104, 107],
                            "bande_haute": [103, 103, 104, 105, 106],
                            "bande_basse": [95, 96, 97, 98, 99],
                        },
                    },
                ),
            ),
        ],
        "- RSI < 30 et > 70 sont des repères, pas des ordres.\n- Le MACD compare des moyennes et peut produire des faux signaux.\n- Bollinger reflète aussi la volatilité.",
    ),
    _lesson(
        7, "INTERMEDIAIRE", 3, "Diversification et gestion du risque",
        "Mesurer la concentration et comprendre les explications du modèle.", 20,
        "Ton portefeuille contient surtout une seule action. La diversification réduit-elle tous les risques, et que mesure le HHI ?",
        [
            (
                _card(
                    "Volatilité",
                    "La volatilité mesure la dispersion des rendements autour de leur moyenne. Elle résume une variabilité passée, sans dire à elle seule si le prix va monter ou baisser.",
                    kai="Dans Kairo : consulte les métriques de Risque.",
                ),
                _q(
                    "Une volatilité historique élevée signifie surtout que :",
                    ["Les rendements ont beaucoup varié", "Le prix va forcément baisser", "Le gain est garanti", "Le risque est nul"],
                    0,
                    "La volatilité résume l'amplitude des variations observées, pas leur direction future.",
                ),
            ),
            (
                _card(
                    "Diversification",
                    "Répartir sur plusieurs actifs imparfaitement corrélés réduit certains risques propres à une entreprise. Le risque systémique, qui touche le marché entier, demeure.",
                    kai="Dans Kairo : observe les actifs et leur concentration dans Risque.",
                ),
                _q(
                    "Quel risque une diversification ne supprime-t-elle pas ?",
                    ["Le risque propre à une société", "Le risque systémique de marché", "Le risque d'un secteur unique", "Le risque d'une position isolée"],
                    1,
                    "Une crise peut toucher plusieurs actifs à la fois ; diversifier ne l'annule pas.",
                ),
            ),
            (
                _card(
                    "HHI : concentration des poids",
                    "Le HHI additionne les carrés des poids du portefeuille. Plus il est élevé, plus les poids sont concentrés ; il dépend aussi du nombre d'actifs.",
                    exemple="Deux actifs à 60 % et 40 % donnent 0,60² + 0,40² = 0,52.",
                    kai="Dans Kairo : repère le HHI sur la page Risque.",
                ),
                _calc(
                    "Un portefeuille contient deux actifs à 60 % et 40 %. Calcule son HHI.",
                    "", 0.52, 0.01,
                    "0,60² + 0,40²",
                    "0,36 + 0,16 = 0,52. Plus ce score est grand, plus les poids sont concentrés.",
                ),
            ),
            (
                _card(
                    "Random Forest et SHAP",
                    "Une Random Forest combine plusieurs arbres pour produire une prédiction. SHAP attribue des contributions locales aux variables ; cela explique le modèle, sans prouver une causalité.",
                    kai="Dans Kairo : examine la prédiction et SHAP dans Prédictions IA.",
                ),
                _q(
                    "Le graphique SHAP ci-dessous montre une contribution positive. Quelle lecture est juste ?",
                    ["Elle pousse la prédiction vers la hausse", "Elle garantit un rendement positif", "Elle prouve une causalité", "Elle décrit les frais"],
                    0,
                    "Une contribution positive pousse la sortie du modèle vers la classe ou valeur cible ; ce n'est pas une preuve causale.",
                    visuel={
                        "kind": "barres",
                        "data": [
                            {"nom": "Momentum", "valeur": 0.18},
                            {"nom": "Volatilité", "valeur": -0.07},
                        ],
                    },
                ),
            ),
        ],
        "- La volatilité décrit la dispersion des rendements.\n- Un HHI élevé traduit une plus forte concentration.\n- SHAP explique une prédiction, pas une causalité.",
    ),
    _boss(
        8, "INTERMEDIAIRE", "Quiz : analyser un graphique", "Épreuve de fin de parcours.", 50,
        "Huit questions couvrent tendances, indicateurs, diversification et SHAP.\nSeuil de réussite : 75 %.",
        [
            _q("Une MM20 croise la MM50 par le haut. On parle souvent de :", ["Death cross", "Golden cross", "Survente", "Support garanti"], 1,
               "Golden cross désigne ce croisement haussier ; il reste un signal retardé."),
            _vf("Un RSI inférieur à 30 garantit un rebond.", False,
                "La survente est un repère technique, pas une garantie de retournement."),
            _q("Le MACD compare principalement :", ["Des moyennes mobiles exponentielles", "Le volume et les frais", "Deux indices de concentration", "Le prix et la VaR"], 0,
               "Le MACD est construit à partir de moyennes mobiles exponentielles."),
            _scen("Le prix touche la bande haute après une forte hausse.",
                  "Quelle décision est la plus rigoureuse ?",
                  ["Vendre automatiquement", "Acheter sans limite", "Analyser d'autres éléments et le contexte", "Conclure à une volatilité nulle"],
                  2, "Une bande n'est pas un ordre automatique ; il faut la replacer dans le contexte."),
            _calc("Poids d'un portefeuille : 50 % et 50 %. Quel est le HHI ?", "", 0.5, 0.01,
                  "0,5² + 0,5²", "0,25 + 0,25 = 0,50."),
            _vf("Un HHI plus élevé signifie généralement des poids plus concentrés.", True,
                "Le HHI somme les carrés des poids ; un poids dominant augmente le score."),
            _assoc("Associe le terme à son sens.", [
                {"gauche": "Volatilité", "droite": "Dispersion des rendements"},
                {"gauche": "SHAP positif", "droite": "Contribution vers la sortie positive"},
            ], "La volatilité mesure la dispersion ; SHAP indique une contribution au modèle, pas une causalité."),
            _q("Que permet d'interpréter SHAP ?", ["Une contribution des variables à une prédiction", "Une causalité certaine", "Un rendement garanti", "Le prix exact de demain"], 0,
               "SHAP décompose la sortie du modèle en contributions, sans établir de causalité."),
        ],
    ),
    _lesson(
        9, "EXPERT", 1, "La VaR et le ratio de Sharpe",
        "Calculer VaR, Sharpe et drawdown avec leurs limites.", 20,
        "Un portefeuille de 5 000 € affiche une VaR journalière à 95 % de 150 €. Comment interpréter ce chiffre sans le confondre avec une perte maximale ?",
        [
            (
                _card(
                    "VaR 95 % : quantile de perte",
                    "Une VaR 95 % sur un jour de 150 € estime un seuil dépassé dans environ 5 % des jours, selon le modèle et les données. Les pertes au-delà peuvent être plus fortes.",
                    exemple="Sur 5 000 €, 150 € correspondent à 3 % de la valeur.",
                    kai="Dans Kairo : consulte VaR 95 % dans Risque.",
                ),
                _calc(
                    "Une VaR de 150 € sur un portefeuille de 5 000 € représente quel pourcentage ?",
                    "%", 3.0, 0.01,
                    "150 / 5 000 × 100",
                    "150 / 5 000 = 0,03, soit 3 %. La VaR n'est pas la perte maximale.",
                ),
            ),
            (
                _card(
                    "Sharpe : rendement ajusté du risque",
                    "Sharpe = (rendement du portefeuille − taux sans risque) / volatilité. Il compare rendement excédentaire et variabilité ; il dépend de la période et des hypothèses.",
                    exemple="Rendement 8 %, taux sans risque 2 %, volatilité 6 % : Sharpe = 1.",
                    kai="Dans Kairo : compare les métriques sur la page Risque.",
                ),
                _calc(
                    "Rendement 8 %, taux sans risque 2 %, volatilité 6 %. Calcule le Sharpe.",
                    "", 1.0, 0.01,
                    "(8 − 2) / 6",
                    "Le rendement excédentaire est 6 % ; divisé par 6 % de volatilité, le ratio vaut 1.",
                ),
            ),
            (
                _card(
                    "Drawdown maximal",
                    "Le drawdown mesure la baisse depuis un précédent sommet jusqu'à un creux. Le maximum est la plus forte baisse observée sur la période étudiée.",
                    exemple="Sommet 5 000 €, creux 4 000 € : drawdown de 20 %.",
                    kai="Dans Kairo : observe l'historique du portefeuille et ses baisses.",
                ),
                _calc(
                    "La valeur passe d'un sommet de 5 000 € à un creux de 4 000 €. Quel est le drawdown ?",
                    "%", 20.0, 0.01,
                    "(5 000 − 4 000) / 5 000 × 100",
                    "La baisse de 1 000 € représente 20 % du sommet. Ce n'est pas une prévision.",
                ),
            ),
        ],
        "- La VaR est un seuil probabiliste, pas une perte maximale.\n- Sharpe rapporte rendement excédentaire et volatilité.\n- Le drawdown décrit une baisse passée depuis un sommet.",
    ),
    _lesson(
        10, "EXPERT", 2, "Le stress testing bancaire",
        "Comparer les bilans bancaires sous un scénario défavorable.", 25,
        "Une récession augmente les défauts de crédit. Comment un test de résistance suit-il ces effets dans une banque conventionnelle ou participative ?",
        [
            (
                _card(
                    "Scénario de stress",
                    "Un stress test applique des chocs hypothétiques aux expositions d'une banque. Il explore sa résilience ; il ne prédit pas exactement la prochaine crise.",
                    kai="Dans Kairo : choisis un scénario sur Stress tests bancaires.",
                ),
                _q(
                    "À quoi sert un scénario de stress ?",
                    ["Garantir l'absence de pertes", "Explorer les effets d'un choc hypothétique", "Prédire exactement la date d'une crise", "Remplacer les fonds propres"],
                    1,
                    "Le scénario mesure une vulnérabilité sous hypothèses données, pas une prédiction certaine."),
            ),
            (
                _card(
                    "Solvabilité",
                    "Le ratio de solvabilité compare les fonds propres aux actifs pondérés par le risque. Un choc peut réduire les fonds propres ou augmenter les expositions risquées.",
                    kai="Dans Kairo : compare les indicateurs avant et après le choc.",
                ),
                _calc(
                    "Une banque a 900 000 € de fonds propres pour 10 000 000 € d'actifs pondérés. Quel est son ratio ?",
                    "%", 9.0, 0.01,
                    "900 000 / 10 000 000 × 100",
                    "900 000 / 10 000 000 = 9 %. Ce ratio est un indicateur, à comparer aux exigences applicables."),
            ),
            (
                _card(
                    "NPL : prêts non performants",
                    "Le taux NPL mesure la part des prêts classés non performants. Une hausse peut conduire à plus de provisions et de pertes, sans mesurer directement la solvabilité.",
                    exemple="7 prêts non performants sur 100 donnent un taux NPL de 7 %.",
                    kai="Dans Kairo : suis les créances douteuses après le scénario.",
                ),
                _calc(
                    "Sur 100 prêts, 7 sont non performants. Quel est le taux NPL ?",
                    "%", 7.0, 0.01,
                    "7 / 100 × 100",
                    "7 prêts sur 100 correspondent à 7 %. Ce ratio ne mesure pas directement le capital disponible."),
            ),
            (
                _card(
                    "Modèles bancaires",
                    "Une banque conventionnelle prête généralement avec intérêt. Une banque participative utilise des contrats conformes à ses principes, souvent liés à un actif ou au partage de risque ; son exposition reste à analyser.",
                    kai="Dans Kairo : compare les deux profils dans Stress tests bancaires.",
                ),
                _scen(
                    "Une banque voit ses NPL augmenter après un choc de récession.",
                    "Quelle interprétation est la plus juste ?",
                    ["Davantage de prêts sont en difficulté", "La solvabilité est forcément meilleure", "Les dépôts deviennent des fonds propres", "Le choc n'a pas d'effet"],
                    0,
                    "Une hausse du NPL signale davantage de prêts non performants et peut accroître provisions et pertes."),
            ),
        ],
        "- Un stress test explore un scénario hypothétique.\n- Solvabilité et NPL décrivent des risques différents.\n- Compare les expositions, pas seulement le type de banque.",
    ),
    _lesson(
        11, "EXPERT", 3, "L'actuariat : modéliser une prime",
        "Calculer prime pure, prime commerciale, S/P et provision.", 25,
        "Un contrat génère en moyenne 0,05 sinistre par an, coût moyen 4 000 €. Comment passer du coût attendu au tarif et suivre l'équilibre technique ?",
        [
            (
                _card(
                    "Prime pure",
                    "La prime pure estime le coût attendu des sinistres : probabilité (ou fréquence) multipliée par sévérité moyenne. Elle ne contient pas les frais ni la marge.",
                    exemple="0,05 × 4 000 € = 200 € de prime pure annuelle.",
                    kai="Dans Kairo : consulte le calcul de prime sur Assurance.",
                ),
                _calc(
                    "Fréquence annuelle 0,05 et sévérité moyenne 4 000 €. Calcule la prime pure.",
                    "€", 200.0, 0.01,
                    "0,05 × 4 000",
                    "La perte attendue est 200 € par an ; fréquence et sévérité doivent porter sur la même période."),
            ),
            (
                _card(
                    "Prime commerciale",
                    "Avec 15 % de frais de gestion et 10 % de marge, prime commerciale = prime pure / (1 − 0,15 − 0,10). Les chargements portent sur la prime commerciale.",
                    exemple="Pour une prime pure de 200 €, le tarif est 200 / 0,75.",
                    kai="Dans Kairo : observe la ventilation de la prime annuelle.",
                ),
                _calc(
                    "Prime pure 200 €, frais 15 %, marge 10 %. Calcule la prime commerciale.",
                    "€", 266.67, 0.02,
                    "200 / (1 − 0,15 − 0,10)",
                    "200 / 0,75 = 266,67 € après arrondi."),
            ),
            (
                _card(
                    "Ratio S/P",
                    "Le ratio sinistres/primes compare les sinistres aux primes acquises sur une même période. Il éclaire l'équilibre technique, sans résumer tous les frais.",
                    exemple="420 000 € de sinistres / 500 000 € de primes = 84 %.",
                    kai="Dans Kairo : examine les indicateurs du module Assurance.",
                ),
                _q(
                    "Un assureur collecte 500 000 € de primes et paie 420 000 € de sinistres. Quel est le ratio S/P ?",
                    ["84 %", "119 %", "16 %", "420 %"],
                    0,
                    "420 000 / 500 000 = 84 %. Le ratio seul ne résume pas tous les frais."),
            ),
            (
                _card(
                    "Provision pour sinistres",
                    "Une provision pour sinistres à payer estime les engagements restant dus. Elle n'est pas un bénéfice disponible.",
                    exemple="Estimation simplifiée : nombre de sinistres à régler × coût moyen estimé.",
                    kai="Dans Kairo : consulte la provision estimée sur Assurance.",
                ),
                _vf(
                    "Une provision pour sinistres à payer peut être traitée comme un bénéfice déjà disponible.",
                    False,
                    "La provision représente une estimation d'engagements envers les assurés ; elle n'est pas un profit distribuable."),
            ),
        ],
        "- Prime pure = probabilité × sévérité.\n- La prime commerciale ajoute frais et marge par division.\n- S/P et provisions éclairent les engagements techniques.",
    ),
    _boss(
        12, "EXPERT", "Quiz : cas pratiques de gestion", "Épreuve de fin de parcours.", 60,
        "Huit cas couvrent VaR, ratios, banques, assurance et SHAP.\nSeuil de réussite : 75 %. Justifie chaque calcul.",
        [
            _calc("VaR 150 € sur portefeuille de 5 000 €. Quel pourcentage de la valeur ?", "%", 3.0, 0.01,
                  "150 / 5 000 × 100", "La VaR représente 3 % de la valeur ; elle n'est pas une perte maximale."),
            _q("La VaR 95 % 1 jour indique :", ["Une perte maximale certaine", "Un seuil dépassé environ 5 % des jours selon le modèle", "Un gain de 95 %", "La perte annuelle"], 1,
               "Les pertes peuvent dépasser le seuil dans la queue de distribution."),
            _calc("Rendement 10 %, taux sans risque 2 %, volatilité 8 %. Sharpe ?", "", 1.0, 0.01,
                  "(10 − 2) / 8", "Le rendement excédentaire de 8 % divisé par la volatilité de 8 % donne 1."),
            _calc("Sommet du portefeuille 5 000 €, creux 4 500 €. Drawdown ?", "%", 10.0, 0.01,
                  "(5 000 − 4 500) / 5 000 × 100", "La baisse de 500 € représente 10 % du sommet."),
            _scen("Le NPL d'une banque monte sous un scénario de récession.",
                  "Quel phénomène cela reflète-t-il principalement ?",
                  ["Plus de prêts non performants", "Une hausse automatique des fonds propres", "Une baisse des défauts", "Une absence de provisions"],
                  0, "Le NPL suit les prêts non performants ; une hausse peut peser sur provisions et capital."),
            _calc("Prime pure 150 €, frais 15 %, marge 10 %. Prime commerciale ?", "€", 200.0, 0.01,
                  "150 / (1 − 0,15 − 0,10)", "150 / 0,75 = 200 €."),
            _vf("Un ratio S/P de 110 % signifie que les sinistres dépassent les primes acquises.", True,
                "110 % signifie 1,10 € de sinistres pour 1 € de primes acquises, avant autres éléments."),
            _q(
                "Une barre SHAP positive pour une variable signifie généralement :",
                ["Contribution vers la sortie positive du modèle", "Causalité prouvée", "Gain futur garanti", "Frais de gestion"],
                0,
                "SHAP explique une prédiction du modèle ; une contribution n'établit ni causalité ni certitude.",
                visuel={
                    "kind": "barres",
                    "data": [
                        {"nom": "Historique", "valeur": 0.22},
                        {"nom": "Volatilité", "valeur": -0.11},
                    ],
                }),
        ],
    ),
]

PARCOURS = ["DEBUTANT", "INTERMEDIAIRE", "EXPERT"]


def get_lecons_par_parcours(parcours: str) -> list[dict]:
    return sorted(
        [lesson for lesson in LECONS if lesson["parcours"] == parcours],
        key=lambda lesson: lesson["ordre"],
    )


def get_lecon_by_id(lecon_id: int) -> dict | None:
    return next((lesson for lesson in LECONS if lesson["id"] == lecon_id), None)


def get_all_parcours() -> list[str]:
    return PARCOURS.copy()
