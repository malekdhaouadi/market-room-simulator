import { useEffect, useState } from 'react'
import useReducedMotion from '../../animations/useReducedMotion'

/**
 * Returns the progressively revealed text.
 * Under reduced motion returns the full string immediately.
 * No synchronous setState in the effect — the interval starts at i=0 so the
 * first tick already shows the first character, giving the same "resets on
 * text change" behaviour without an explicit setDisplayed('') call.
 */
export default function useTypewriter(text, speed = 28) {
  const reduced = useReducedMotion()
  // Store { source, value } so we can derive an empty display when text changes
  // without calling setState synchronously in the effect.
  const [state, setState] = useState({ source: text, value: '' })

  useEffect(() => {
    if (reduced) return   // render path uses `text` directly when reduced

    let i = 0
    const id = setInterval(() => {
      i += 1
      const slice = text.slice(0, i)
      setState({ source: text, value: slice })
      if (i >= text.length) clearInterval(id)
    }, speed)
    return () => clearInterval(id)
  }, [text, speed, reduced])

  if (reduced) return text
  // If text has changed since the last interval tick, show nothing until the
  // first tick fires (avoids showing stale text from a previous source).
  return state.source === text ? state.value : ''
}
