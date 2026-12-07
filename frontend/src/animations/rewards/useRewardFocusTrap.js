/**
 * Focus-trap hook for reward modals.
 * Traps Tab/Shift+Tab within panelRef.
 * Restores focus to the previously focused element on cleanup.
 * Calls onEscape when Escape is pressed.
 */
import { useEffect } from 'react'

const FOCUSABLE =
  'button:not(:disabled), input:not(:disabled), [tabindex]:not([tabindex="-1"])'

export default function useRewardFocusTrap(panelRef, { onEscape } = {}) {
  useEffect(() => {
    const previous = document.activeElement
    const panel = panelRef.current
    if (!panel) return

    // Focus first focusable element
    panel.querySelector(FOCUSABLE)?.focus()

    function handleKey(e) {
      if (e.key === 'Escape') {
        onEscape?.()
        return
      }
      if (e.key !== 'Tab') return
      const items = [...panel.querySelectorAll(FOCUSABLE)]
      if (!items.length) { e.preventDefault(); return }
      const first = items[0]
      const last  = items[items.length - 1]
      if (e.shiftKey && document.activeElement === first) {
        e.preventDefault()
        last.focus()
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault()
        first.focus()
      }
    }

    document.addEventListener('keydown', handleKey)
    return () => {
      document.removeEventListener('keydown', handleKey)
      previous?.focus?.()
    }
  }, [panelRef, onEscape])
}
