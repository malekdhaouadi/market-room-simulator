const FALLBACK_COLOR = 'rgba(35, 24, 21, 1)'
const colorCache = new Map()
const colorCanvas = typeof document === 'undefined' ? null : document.createElement('canvas')

if (colorCanvas) {
  colorCanvas.width = 1
  colorCanvas.height = 1
}

function getCanvasContext() {
  return colorCanvas?.getContext('2d', { willReadFrequently: true }) || null
}

export function resolveColor(varName, alpha = 1) {
  try {
    if (!colorCanvas || typeof document === 'undefined') return FALLBACK_COLOR
    const value = getComputedStyle(document.documentElement).getPropertyValue(varName).trim()
    if (!value) return FALLBACK_COLOR

    const opacity = Number.isFinite(Number(alpha))
      ? Math.min(1, Math.max(0, Number(alpha)))
      : 1
    const cacheKey = `${varName}|${value}|${opacity}`
    if (colorCache.has(cacheKey)) return colorCache.get(cacheKey)

    const context = getCanvasContext()
    if (!context) return FALLBACK_COLOR
    if (typeof CSS !== 'undefined' && !CSS.supports('color', value)) {
      colorCache.set(cacheKey, FALLBACK_COLOR)
      return FALLBACK_COLOR
    }

    const sentinel = 'rgba(35, 24, 21, 0.99)'
    context.fillStyle = sentinel
    context.fillStyle = value
    if (context.fillStyle === sentinel) {
      colorCache.set(cacheKey, FALLBACK_COLOR)
      return FALLBACK_COLOR
    }

    context.clearRect(0, 0, 1, 1)
    context.fillRect(0, 0, 1, 1)
    const [red, green, blue, sourceAlpha] = context.getImageData(0, 0, 1, 1).data
    const resolved = `rgba(${red}, ${green}, ${blue}, ${Number((sourceAlpha / 255) * opacity).toFixed(3)})`
    colorCache.set(cacheKey, resolved)
    return resolved
  } catch {
    return FALLBACK_COLOR
  }
}
