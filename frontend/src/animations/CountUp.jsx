/**
 * CountUp – animates from `from` to `to` over 900 ms with easeOutExpo.
 * Uses formatMoney or formatNumber from utils/format.js.
 * Renders with the .num class.
 */
import { useEffect, useRef, useState } from 'react'
import { formatMoney, formatNumber } from '../utils/format'
import useReducedMotion from './useReducedMotion'

const DURATION = 900

function easeOutExpo(t) {
  return t === 1 ? 1 : 1 - Math.pow(2, -10 * t)
}

export default function CountUp({
  to,
  from = 0,
  currency,
  digits = 2,
  className = '',
}) {
  const reduced = useReducedMotion()
  const [displayed, setDisplayed] = useState(from)
  const rafRef = useRef(null)
  const startRef = useRef(null)

  useEffect(() => {
    // Under reduced motion we don't animate — the render path uses `to` directly.
    if (reduced) return

    startRef.current = null
    if (rafRef.current) cancelAnimationFrame(rafRef.current)

    function tick(ts) {
      if (startRef.current === null) startRef.current = ts
      const elapsed = ts - startRef.current
      const t = Math.min(elapsed / DURATION, 1)
      const value = from + (to - from) * easeOutExpo(t)
      setDisplayed(value)
      if (t < 1) {
        rafRef.current = requestAnimationFrame(tick)
      }
    }

    rafRef.current = requestAnimationFrame(tick)
    return () => {
      if (rafRef.current) cancelAnimationFrame(rafRef.current)
    }
  }, [to, from, reduced])

  // Under reduced motion show the final value directly without touching state.
  const shown = reduced ? to : displayed

  const formatted = currency
    ? formatMoney(shown, currency)
    : formatNumber(shown, digits)

  return (
    <span className={`num${className ? ` ${className}` : ''}`}>
      {formatted}
    </span>
  )
}
