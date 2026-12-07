/**
 * PlayerToken – the user's avatar that sits on the current node.
 * Hops from previous position to new position when currentIndex changes.
 * Uses sessionStorage to detect cross-visit index changes.
 */
import { useEffect, useRef, useState } from 'react'
import manifest from '../../animations/sprites.manifest.json'

function tokenKey(parcours) {
  return `kairo_map_node_${parcours}`
}

export default function PlayerToken({ position, parcours, currentIndex, userId, reduced }) {
  const avatarKey  = userId ? (localStorage.getItem(`kairo_avatar_${userId}`) ?? 'avatar-ai') : 'avatar-ai'
  const avatarEntry = manifest[avatarKey]

  // Track whether we need to play the hop animation
  const [hopping, setHopping] = useState(false)
  const prevIdxRef = useRef(null)

  useEffect(() => {
    if (reduced) return
    const key = tokenKey(parcours)
    const stored = sessionStorage.getItem(key)
    const prev   = stored !== null ? Number(stored) : null

    if (prev !== null && prev !== currentIndex) {
      setHopping(true)
      const t = setTimeout(() => setHopping(false), 720)
      return () => clearTimeout(t)
    }
  }, [currentIndex, parcours, reduced])

  // Always store current index for next visit
  useEffect(() => {
    sessionStorage.setItem(tokenKey(parcours), String(currentIndex))
  }, [currentIndex, parcours])

  if (!avatarEntry || !position) return null

  return (
    <div
      className={`gm-token${hopping && !reduced ? ' is-hopping' : ''}`}
      style={{ left: position.left, top: position.top }}
      aria-hidden="true"
    >
      <img
        src={avatarEntry.src}
        alt=""
        width={36}
        height={36}
        style={{ borderRadius: '50%', objectFit: 'contain', display: 'block' }}
      />
    </div>
  )
}
