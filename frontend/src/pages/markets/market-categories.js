export const categoryLabels = {
  INDICE: 'Indices',
  ACTION_FR: 'Actions françaises',
  ACTION_US: 'Actions américaines',
  DEVISE: 'Devises',
  MATIERE_PREMIERE: 'Matières premières',
  OBLIGATION: 'Obligations',
  ETF: 'ETF',
}
export const categoryOrder = Object.keys(categoryLabels)

const etfSymbols = new Set(['EWQ'])

export function favoritesStorageKey(userId) {
  return userId ? `kairo_favorites_${userId}` : ''
}

export function categoryForAsset(asset) {
  if (asset.type === 'ACTION') {
    if (etfSymbols.has(asset.symbole)) return 'ETF'
    return asset.symbole.endsWith('.PA') ? 'ACTION_FR' : 'ACTION_US'
  }
  return asset.type
}

export function readFavorites(storageKey) {
  if (!storageKey) return new Set()
  try {
    const stored = JSON.parse(localStorage.getItem(storageKey) || '[]')
    return new Set(Array.isArray(stored) ? stored.filter((item) => typeof item === 'string') : [])
  } catch {
    return new Set()
  }
}
