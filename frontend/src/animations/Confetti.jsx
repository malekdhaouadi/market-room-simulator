/**
 * Confetti – pure DOM + CSS particles.
 * ~40 particles, palette from CSS variables only.
 * Burst from `origin` { x, y } (px from viewport top-left).
 * Auto-removes after 2 200 ms.
 * Disabled under prefers-reduced-motion.
 */
import { useEffect, useRef } from 'react'
import useReducedMotion from './useReducedMotion'

const VARS = ['--sceptre', '--cerulean', '--cream', '--soil']
const SHAPES = ['square', 'rect', 'circle']
const LIFETIME = 2200   // ms
const GRAVITY = 980     // px/s²

function rand(min, max) {
  return min + Math.random() * (max - min)
}

function resolveVar(name) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim()
}

export default function Confetti({ origin = { x: 0, y: 0 }, count = 40 }) {
  const reduced = useReducedMotion()
  const containerRef = useRef(null)

  useEffect(() => {
    if (reduced) return
    const container = containerRef.current
    if (!container) return

    const colors = VARS.map(resolveVar)
    const particles = []

    for (let i = 0; i < count; i++) {
      const el = document.createElement('div')
      const color = colors[Math.floor(Math.random() * colors.length)]
      const shape = SHAPES[Math.floor(Math.random() * SHAPES.length)]
      const size = rand(6, 13)

      el.style.cssText = [
        'position:fixed',
        `left:${origin.x}px`,
        `top:${origin.y}px`,
        `width:${shape === 'rect' ? size * 2 : size}px`,
        `height:${size}px`,
        `background:${color}`,
        `border-radius:${shape === 'circle' ? '50%' : shape === 'square' ? '2px' : '1px'}`,
        'pointer-events:none',
        'will-change:transform,opacity',
        'z-index:9999',
      ].join(';')

      container.appendChild(el)

      const angle = rand(-Math.PI * 1.1, -Math.PI * 0.1) // mostly upward
      const speed = rand(220, 520)
      const vx = Math.cos(angle) * speed
      const vy = Math.sin(angle) * speed
      const spin = rand(-720, 720) // deg/s
      const drift = rand(-40, 40)  // horizontal drift px/s²

      particles.push({ el, vx, vy, spin, drift, x: 0, y: 0, rotation: 0 })
    }

    let startTime = null
    let rafId

    function tick(ts) {
      if (!startTime) startTime = ts
      const elapsed = (ts - startTime) / 1000 // seconds

      const progress = Math.min(elapsed / (LIFETIME / 1000), 1)
      // Fade starts at 70% lifetime
      const opacity = progress > 0.7 ? 1 - (progress - 0.7) / 0.3 : 1

      for (const p of particles) {
        p.x = p.vx * elapsed + 0.5 * p.drift * elapsed * elapsed
        p.y = p.vy * elapsed + 0.5 * GRAVITY * elapsed * elapsed
        p.rotation = p.spin * elapsed

        p.el.style.transform = `translate(${p.x}px,${p.y}px) rotate(${p.rotation}deg)`
        p.el.style.opacity = opacity
      }

      if (progress < 1) {
        rafId = requestAnimationFrame(tick)
      } else {
        cleanup()
      }
    }

    function cleanup() {
      cancelAnimationFrame(rafId)
      for (const p of particles) p.el.remove()
    }

    rafId = requestAnimationFrame(tick)
    return () => {
      cancelAnimationFrame(rafId)
      for (const p of particles) {
        if (p.el.parentNode) p.el.remove()
      }
    }
  }, [origin.x, origin.y, count, reduced])

  return <div ref={containerRef} aria-hidden="true" />
}
