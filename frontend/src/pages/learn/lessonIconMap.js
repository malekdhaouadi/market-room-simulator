/**
 * Maps lesson titles (by keyword) to static sprite keys.
 * Edit this file to adjust icon assignments.
 * Keys are lowercased substrings to match against lesson.titre.toLowerCase().
 */
const ICON_MAP = [
  { keywords: ['action', 'titre', 'propriét'],           sprite: 'icon-market'    },
  { keywords: ['acheter', 'vendre', 'ordre'],             sprite: 'icon-market'    },
  { keywords: ['stop-loss', 'stop loss', 'protéger'],     sprite: 'icon-risk'      },
  { keywords: ['support', 'résistance', 'niveau'],        sprite: 'icon-market'    },
  { keywords: ['moyenne', 'rsi', 'indicateur'],           sprite: 'icon-ai'        },
  { keywords: ['diversification', 'risque', 'répartir'], sprite: 'icon-risk'      },
  { keywords: ['var', 'sharpe', 'métrique'],              sprite: 'icon-risk'      },
  { keywords: ['stress', 'bancaire', 'banque'],           sprite: 'icon-stress'    },
  { keywords: ['actuariat', 'prime', 'assurance'],        sprite: 'icon-insurance' },
  { keywords: ['portefeuille', 'gestion'],                sprite: 'icon-portfolio' },
  { keywords: ['quiz', 'cas pratique'],                   sprite: 'icon-ai'        },
  { keywords: ['ai', 'ia', 'intelligence', 'shap'],       sprite: 'icon-ai'        },
]

/** Returns the sprite key for a given lesson title, falling back to 'icon-market'. */
export function spriteForLecon(titre = '') {
  const lower = titre.toLowerCase()
  for (const { keywords, sprite } of ICON_MAP) {
    if (keywords.some(k => lower.includes(k))) return sprite
  }
  return 'icon-market'
}
