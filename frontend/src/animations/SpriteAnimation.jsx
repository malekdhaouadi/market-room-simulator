/**
 * SpriteAnimation – rAF-driven sprite sheet player.
 * Drives background-position directly via a ref to avoid per-frame re-renders.
 *
 * Props
 * ─────
 * sprite          manifest key (string, required)
 * mode            "once" | "loop" | "pingpong" | "hold"  (default "loop")
 * fps             frames per second (default 10); overridden by frameDurations
 * frameDurations  number[] ms per frame; length must equal total frames used
 * frame           controlled static frame index (overrides animation)
 * playing         boolean (default true)
 * startFrame      first frame index (default 0)
 * endFrame        last frame index (default frames-1)
 * delay           ms before playback starts (default 0)
 * onComplete      () => void  called when animation ends (once/hold)
 * onFrame         (index) => void  called each time frame changes
 * size            px number or CSS length string applied to width
 * alt / ariaLabel accessible label (renders visually-hidden span)
 * className       extra class on the wrapper div
 *
 * Imperative ref API (via forwardRef)
 * ────────────────────────────────────
 * ref.current.play()
 * ref.current.pause()
 * ref.current.restart()
 * ref.current.goTo(index)
 */

import {
  forwardRef,
  useEffect,
  useImperativeHandle,
  useRef,
  useState,
} from 'react'
import manifest from './sprites.manifest.json'
import useReducedMotion from './useReducedMotion'

function bgPosition(col, totalCols, row, totalRows) {
  const x = totalCols === 1 ? 0 : (col / (totalCols - 1)) * 100
  const y = totalRows === 1 ? 0 : (row / (totalRows - 1)) * 100
  return `${x}% ${y}%`
}

const SpriteAnimation = forwardRef(function SpriteAnimation(props, ref) {
  const {
    sprite,
    mode = 'loop',
    fps = 10,
    frameDurations,
    frame: controlledFrame,
    playing = true,
    startFrame = 0,
    delay = 0,
    onComplete,
    onFrame,
    size,
    alt,
    ariaLabel,
    className = '',
  } = props

  const reduced = useReducedMotion()
  const entry = manifest[sprite]

  // Resolve endFrame after we know if manifest entry exists
  const totalFrames = entry?.frames ?? 1
  const endFrameProp =
    props.endFrame !== undefined ? props.endFrame : totalFrames - 1

  // Ref to the DOM node — we write style directly
  const divRef = useRef(null)

  // Internal animation state kept in a ref (no re-renders per frame)
  const stateRef = useRef({
    currentFrame: startFrame,
    direction: 1,         // +1 or -1 (for pingpong)
    lastTime: null,
    elapsed: 0,
    delayLeft: delay,
    done: false,
    playing,
  })

  // Track loaded state via React state (one render on load)
  const [loaded, setLoaded] = useState(false)

  // ── preload ──────────────────────────────────────────────────────────────
  useEffect(() => {
    if (!entry) return
    setLoaded(false)
    const img = new Image()
    img.onload = () => setLoaded(true)
    img.onerror = () => setLoaded(false)
    img.src = entry.src
  }, [entry?.src]) // eslint-disable-line react-hooks/exhaustive-deps

  // ── apply a frame to the DOM node ────────────────────────────────────────
  const applyFrame = (index) => {
    const el = divRef.current
    if (!el || !entry) return
    const { cols, rows, cellW, cellH } = entry
    const col = index % cols
    const row = Math.floor(index / cols)
    el.style.backgroundPosition = bgPosition(col, cols, row, rows)
    el.style.backgroundSize = `${cols * 100}% ${rows * 100}%`
    el.style.aspectRatio = `${cellW} / ${cellH}`
    onFrame?.(index)
  }

  // ── reduced-motion: show last frame immediately ──────────────────────────
  useEffect(() => {
    if (!loaded) return
    if (reduced) {
      applyFrame(endFrameProp)
      onComplete?.()
    }
  }, [reduced, loaded]) // eslint-disable-line react-hooks/exhaustive-deps

  // ── controlled static frame ───────────────────────────────────────────────
  useEffect(() => {
    if (controlledFrame !== undefined && loaded) {
      applyFrame(controlledFrame)
    }
  }, [controlledFrame, loaded]) // eslint-disable-line react-hooks/exhaustive-deps

  // ── sync playing flag into the ref ───────────────────────────────────────
  useEffect(() => {
    stateRef.current.playing = playing
  }, [playing])

  // ── rAF loop ──────────────────────────────────────────────────────────────
  useEffect(() => {
    if (!loaded || reduced || controlledFrame !== undefined) return

    const s = stateRef.current
    s.currentFrame = startFrame
    s.direction = 1
    s.lastTime = null
    s.elapsed = 0
    s.delayLeft = delay
    s.done = false
    s.playing = playing

    // Apply initial frame immediately
    applyFrame(startFrame)

    let rafId

    function frameDuration(idx) {
      if (frameDurations && idx < frameDurations.length) return frameDurations[idx]
      return 1000 / fps
    }

    function tick(ts) {
      if (s.done) return

      if (!s.playing) {
        rafId = requestAnimationFrame(tick)
        return
      }

      if (s.lastTime === null) {
        s.lastTime = ts
        rafId = requestAnimationFrame(tick)
        return
      }

      const dt = ts - s.lastTime
      s.lastTime = ts

      // Delay before first frame advance
      if (s.delayLeft > 0) {
        s.delayLeft -= dt
        rafId = requestAnimationFrame(tick)
        return
      }

      s.elapsed += dt
      const dur = frameDuration(s.currentFrame)

      if (s.elapsed < dur) {
        rafId = requestAnimationFrame(tick)
        return
      }

      s.elapsed -= dur

      // Advance frame
      let next = s.currentFrame + s.direction

      if (mode === 'once' || mode === 'hold') {
        if (next > endFrameProp) {
          if (mode === 'hold') {
            applyFrame(endFrameProp)
          }
          s.done = true
          onComplete?.()
          return
        }
        s.currentFrame = next
        applyFrame(next)
      } else if (mode === 'loop') {
        if (next > endFrameProp) next = startFrame
        s.currentFrame = next
        applyFrame(next)
      } else if (mode === 'pingpong') {
        if (next > endFrameProp) {
          s.direction = -1
          next = endFrameProp - 1
        } else if (next < startFrame) {
          s.direction = 1
          next = startFrame + 1
        }
        s.currentFrame = next
        applyFrame(next)
      }

      rafId = requestAnimationFrame(tick)
    }

    rafId = requestAnimationFrame(tick)
    return () => {
      cancelAnimationFrame(rafId)
    }
  }, [ // eslint-disable-line react-hooks/exhaustive-deps
    loaded, reduced, controlledFrame,
    sprite, mode, fps, startFrame, endFrameProp, delay, playing,
    // frameDurations is intentionally left out of the deps array — callers
    // should memoize it. Including it would restart the loop on every render.
  ])

  // ── imperative handle ─────────────────────────────────────────────────────
  useImperativeHandle(ref, () => ({
    play() {
      stateRef.current.playing = true
      stateRef.current.done = false
    },
    pause() {
      stateRef.current.playing = false
    },
    restart() {
      const s = stateRef.current
      s.currentFrame = startFrame
      s.direction = 1
      s.elapsed = 0
      s.delayLeft = delay
      s.done = false
      s.playing = true
      applyFrame(startFrame)
    },
    goTo(index) {
      stateRef.current.currentFrame = index
      stateRef.current.playing = false
      applyFrame(index)
    },
  }), [startFrame, delay]) // eslint-disable-line react-hooks/exhaustive-deps

  if (!entry) return null
  if (!loaded) {
    // Reserve the space with the correct aspect ratio but no content
    const { cellW, cellH } = entry
    const w = typeof size === 'number' ? `${size}px` : (size ?? undefined)
    return (
      <div
        className={className}
        style={{ width: w, aspectRatio: `${cellW} / ${cellH}` }}
        aria-hidden="true"
      />
    )
  }

  const w = typeof size === 'number' ? `${size}px` : (size ?? undefined)
  const label = ariaLabel ?? alt

  return (
    <div
      ref={divRef}
      className={className}
      style={{
        width: w,
        backgroundImage: `url(${entry.src})`,
        backgroundRepeat: 'no-repeat',
        imageRendering: 'auto',
      }}
      role={label ? 'img' : undefined}
      aria-label={label || undefined}
    >
      {label && (
        <span className="visually-hidden">{label}</span>
      )}
    </div>
  )
})

export default SpriteAnimation
