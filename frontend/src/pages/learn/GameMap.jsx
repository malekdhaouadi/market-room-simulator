/**
 * GameMap – illustrated game-map path section for /learn.
 *
 * Replaces the old SVG PathMap. Absolutely positions HTML nodes over
 * a background image. No SVG connectors, no ref-based measurement.
 *
 * Uses:
 *   mapConfig.js   – per-parcours node coordinates in ORIGINAL px
 *   mapMap.css     – all map styles
 *   MapNode.jsx    – individual lesson pad
 *   MapBadgeNode.jsx – badge trophy node
 *   PlayerToken.jsx  – avatar token
 *   FallbackMap.jsx  – vertical fallback when no image exists
 */
import { useEffect, useRef, useState } from 'react'
import { useLocation } from 'react-router-dom'
import manifest from '../../animations/sprites.manifest.json'
import useReducedMotion from '../../animations/useReducedMotion'
import useAuth from '../../context/useAuth'
import MAP_CONFIG, { origToPercent } from './mapConfig.js'
import MapNode from './MapNode'
import MapBadgeNode from './MapBadgeNode'
import PlayerToken from './PlayerToken'
import FallbackMap from './FallbackMap'
import './mapMap.css'

const BADGE_SPRITE_MAP = {
  DEBUTANT:      'badge_debutant',
  INTERMEDIAIRE: 'badge_intermediaire',
  EXPERT:        'badge_expert',
}

function WorldHeader({ parcours, lecons }) {
  const cfg   = MAP_CONFIG[parcours]
  const nodes = lecons?.lecons ?? []
  const done  = nodes.filter(n => n.statut === 'TERMINE').length
  const total = nodes.length

  return (
    <div className="gm-world-header">
      <span className="gm-world-label">
        Monde {cfg.world.numero} · {cfg.world.nom}
      </span>
      <div className="gm-progress-bar" aria-label={`${done}/${total} niveaux terminés`}>
        {Array.from({ length: total }, (_, i) => (
          <div key={i} className={`gm-progress-seg${i < done ? ' is-done' : ''}`} />
        ))}
      </div>
      <span className="gm-progress-count num">{done}/{total}</span>
    </div>
  )
}

export default function GameMap({ lecons, parcours, badgeCode }) {
  const { user } = useAuth()
  const reduced  = useReducedMotion()
  const location = useLocation()
  const isCalibrate = new URLSearchParams(location.search).has('calibrate')
  const imgRef   = useRef(null)

  const [calibrateLabel, setCalibrateLabel] = useState(null)
  const [worldUnlock, setWorldUnlock]       = useState(null)

  const cfg     = MAP_CONFIG[parcours]
  const entry   = cfg?.mapKey ? manifest[cfg.mapKey] : null
  const nodes   = lecons?.lecons ?? []

  // Snapshot seen-done IDs on first render (star burst for already-done nodes)
  const [seenDone] = useState(
    () => new Set(nodes.filter(l => l.statut === 'TERMINE').map(l => l.id)),
  )

  // Detect all-4-done → show world unlock toast
  const prevDoneRef = useRef(null)
  useEffect(() => {
    const done = nodes.filter(n => n.statut === 'TERMINE').length
    if (prevDoneRef.current !== null && prevDoneRef.current < 4 && done === 4) {
      setWorldUnlock(parcours)
      const t = setTimeout(() => setWorldUnlock(null), 3200)
      return () => clearTimeout(t)
    }
    prevDoneRef.current = done
  }, [nodes, parcours])

  // Current node index (first DEBLOQUE, or last if all done)
  const currentIdx = nodes.findIndex(n => n.statut === 'DEBLOQUE')
  const activeIdx  = currentIdx >= 0 ? currentIdx : nodes.length - 1

  // Convert original-px coords to %
  function toPos(x, y) {
    if (!entry) return { left: '50%', top: '50%' }
    const pct = origToPercent(x, y, entry)
    return { left: `${pct.left.toFixed(2)}%`, top: `${pct.top.toFixed(2)}%` }
  }

  // Calibration: click → print in original px
  function handleCalibrate(e) {
    if (!isCalibrate || !imgRef.current || !entry) return
    const rect = imgRef.current.getBoundingClientRect()
    const relX = e.clientX - rect.left
    const relY = e.clientY - rect.top
    const [cropL, cropT, cropR, cropB] = entry.crop
    const cropW = cropR - cropL
    const cropH = cropB - cropT
    const origX = Math.round(cropL + (relX / rect.width)  * cropW)
    const origY = Math.round(cropT + (relY / rect.height) * cropH)
    const msg   = `orig px: (${origX}, ${origY})`
    // eslint-disable-next-line no-console
    console.log(msg)
    setCalibrateLabel(msg)
  }

  const badgeSpriteCode = BADGE_SPRITE_MAP[parcours]
  const unlocked        = nodes.length > 0 && nodes.every(n => n.statut === 'TERMINE')

  // No image → vertical fallback
  if (!entry) {
    return (
      <div>
        <WorldHeader parcours={parcours} lecons={lecons} />
        <FallbackMap lecons={lecons} />
      </div>
    )
  }

  return (
    <div>
      <WorldHeader parcours={parcours} lecons={lecons} />

      <div
        className="gm-wrap"
        style={{ aspectRatio: `${entry.w} / ${entry.h}` }}
      >
        {/* Background map image */}
        <img
          ref={imgRef}
          src={entry.src}
          alt={`Carte ${cfg.world.nom}`}
          className="gm-img"
          decoding="async"
          draggable={false}
        />

        {/* Calibration click overlay */}
        {isCalibrate && (
          <div
            className="gm-calibrate-overlay"
            role="presentation"
            onClick={handleCalibrate}
            aria-hidden="true"
          />
        )}

        {/* Decorative pads (no interaction) */}
        {cfg.decorative.map((d, i) => {
          const pos = toPos(d.x, d.y)
          return (
            <div
              key={i}
              className="gm-node"
              style={{ left: pos.left, top: pos.top }}
              aria-hidden="true"
            >
              <div className="gm-pad is-locked" style={{ opacity: 0.3 }} />
            </div>
          )
        })}

        {/* Lesson nodes */}
        {cfg.nodes.map((nodeCfg, i) => {
          const lecon = nodes[i]
          if (!lecon) return null
          return (
            <MapNode
              key={lecon.id}
              lecon={lecon}
              position={toPos(nodeCfg.x, nodeCfg.y)}
              seenDone={seenDone.has(lecon.id)}
              isBoss={!!nodeCfg.boss}
              reduced={reduced}
            />
          )
        })}

        {/* Badge node */}
        <MapBadgeNode
          position={toPos(cfg.badge.x, cfg.badge.y)}
          parcours={parcours}
          unlocked={unlocked}
          userId={user?.id}
          reduced={reduced}
        />

        {/* Player token on current node */}
        {cfg.nodes[activeIdx] && (
          <PlayerToken
            position={toPos(cfg.nodes[activeIdx].x, cfg.nodes[activeIdx].y)}
            parcours={parcours}
            currentIndex={activeIdx}
            userId={user?.id}
            reduced={reduced}
          />
        )}
      </div>

      {/* World-unlock toast */}
      {worldUnlock && !reduced && (
        <div className="gm-world-unlock" aria-live="assertive">
          Nouveau monde débloqué !
        </div>
      )}

      {/* Calibration HUD */}
      {isCalibrate && calibrateLabel && (
        <div className="gm-calibrate-label">{calibrateLabel}</div>
      )}
    </div>
  )
}
