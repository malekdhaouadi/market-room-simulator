/**
 * mapConfig.js
 * Per-parcours game-map configuration.
 *
 * Coordinates are in ORIGINAL image pixels (origW × origH from the manifest).
 * GameMap converts them to % using manifest.crop and manifest.w/h.
 *
 * To calibrate: add ?calibrate=1 to the /learn URL, then click on the map image.
 * The console and an on-screen overlay will print the clicked point in original px.
 */

export const WORLD_NAMES = {
  DEBUTANT:      { numero: 1, nom: 'Les fondations' },
  INTERMEDIAIRE: { numero: 2, nom: "L'analyste"     },
  EXPERT:        { numero: 3, nom: 'Le stratège'    },
}

/**
 * nodes[]: lesson pads in lesson order (ordre 1..4).
 *   x, y  — centre of the pad in ORIGINAL image pixels
 *   boss  — true for the final / boss lesson
 *
 * badge: position of the trophy / shield node in original px.
 *
 * decorative: extra pads to highlight visually (no click, no state).
 */
const MAP_CONFIG = {
  DEBUTANT: {
    mapKey: 'map-debutant',
    world: WORLD_NAMES.DEBUTANT,
    nodes: [
      { x: 415, y: 605 },
      { x: 560, y: 520 },
      { x: 705, y: 440 },
      { x: 840, y: 370, boss: true },
    ],
    badge: { x: 1055, y: 120 },
    decorative: [
      { x: 950, y: 275 },
    ],
  },

  INTERMEDIAIRE: {
    mapKey: 'map-intermediaire',
    world: WORLD_NAMES.INTERMEDIAIRE,
    nodes: [
      { x: 513, y: 660 },
      { x: 675, y: 640 },
      { x: 487, y: 555 },
      { x: 655, y: 528, boss: true },
    ],
    badge: { x: 930, y: 100 },
    decorative: [],
  },

  // EXPERT: no image yet — GameMap falls back to FallbackMap automatically
  EXPERT: {
    mapKey: null,          // triggers FallbackMap
    world: WORLD_NAMES.EXPERT,
    nodes: [
      { x: 0, y: 0 },
      { x: 0, y: 0 },
      { x: 0, y: 0 },
      { x: 0, y: 0, boss: true },
    ],
    badge: { x: 0, y: 0 },
    decorative: [],
  },
}

export default MAP_CONFIG

/**
 * Convert an (x, y) point in ORIGINAL image pixels to percentage values
 * suitable for CSS `left` / `top` on the displayed image.
 *
 * The manifest crop box is [left, top, right, bottom] in original pixels.
 * origW / origH are the full source dimensions.
 * w / h are the final output WebP dimensions.
 *
 * We only need the crop box to know which portion of the original was kept.
 */
export function origToPercent(x, y, entry) {
  if (!entry || !entry.crop) return { left: 0, top: 0 }
  const [cropL, cropT, cropR, cropB] = entry.crop
  const cropW = cropR - cropL
  const cropH = cropB - cropT
  // Shift to cropped coordinate space, then to percent
  const left = ((x - cropL) / cropW) * 100
  const top  = ((y - cropT) / cropH) * 100
  return {
    left: Math.max(0, Math.min(100, left)),
    top:  Math.max(0, Math.min(100, top)),
  }
}
