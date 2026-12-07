/**
 * Per-sprite animation presets.
 * Keys match the manifest keys in sprites.manifest.json.
 */

export const STREAK_FRAME_BY_DAY = [0, 1, 2, 3, 5, 5, 6, 7]
// index = day count (0–7+); values are frame indices in the streak sheet.
// Day 8+ uses the last entry.

export function streakFrameForDay(days) {
  const idx = Math.min(Math.max(0, days), STREAK_FRAME_BY_DAY.length - 1)
  return STREAK_FRAME_BY_DAY[idx]
}

/** Default preset per sprite key. Applied by SpriteAnimation when no explicit
 *  props are provided. SpriteAnimation itself does NOT import this — callers
 *  spread the preset onto the component (see RewardModals). */
const spriteConfig = {
  'capital-chest': {
    mode: 'hold',
    frameDurations: [160, 160, 160, 170, 170, 170, 170, 200, 0],
  },

  'badge-debutant': {
    mode: 'hold',
    frameDurations: [80, 80, 100, 140, 120, 120, 120, 120, 0],
  },
  'badge-intermediaire': {
    mode: 'hold',
    frameDurations: [80, 80, 100, 140, 120, 120, 120, 120, 0],
  },
  'badge-expert': {
    mode: 'hold',
    frameDurations: [80, 80, 100, 140, 120, 120, 120, 120, 0],
  },

  // "ignite" sequence: plays frames 0..7 at 110 ms then holds.
  'streak-ignite': {
    mode: 'hold',
    fps: 110,
  },

  // "ai-brain" loops frames 0..6 at 9 fps; caller goTo(7) when task ends.
  'ai-brain': {
    mode: 'loop',
    fps: 9,
    endFrame: 6,
  },

  // "chart-build": loop with 700 ms pause on the last frame (frame 7).
  // Implemented via frameDurations: frames 0–6 at ~125 ms, frame 7 = 700 ms.
  'chart-build': {
    mode: 'loop',
    frameDurations: [125, 125, 125, 125, 125, 125, 125, 700],
  },
}

export default spriteConfig
