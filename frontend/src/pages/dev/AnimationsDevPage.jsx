/**
 * Dev-only page: /dev/animations
 * Rendered only when import.meta.env.DEV === true.
 * Provides buttons for every celebration type and a per-sprite player
 * with play/pause/restart and a frame slider.
 */
import { useRef, useState } from 'react'
import SpriteAnimation from '../../animations/SpriteAnimation'
import useRewards from '../../animations/rewards/useRewards'
import manifest from '../../animations/sprites.manifest.json'

const SHEET_KEYS  = Object.entries(manifest).filter(([, e]) => e.type === 'sheet').map(([k]) => k)
const STATIC_KEYS = Object.entries(manifest).filter(([, e]) => e.type === 'static').map(([k]) => k)

function SpritePlayer({ spriteKey }) {
  const ref = useRef(null)
  const entry = manifest[spriteKey]
  const totalFrames = entry?.frames ?? 1
  const [frame, setFrame] = useState(null) // null = animated

  return (
    <div style={{ border: '1px solid var(--border)', borderRadius: 'var(--radius-card)', padding: 12 }}>
      <p style={{ fontWeight: 600, marginBottom: 8 }}>{spriteKey}</p>
      <SpriteAnimation
        ref={ref}
        sprite={spriteKey}
        mode={entry?.type === 'static' ? undefined : 'loop'}
        frame={frame ?? undefined}
        fps={8}
        size={120}
        alt={spriteKey}
      />
      {entry?.type === 'sheet' && (
        <div style={{ marginTop: 8, display: 'flex', flexWrap: 'wrap', gap: 6 }}>
          <button className="btn" type="button" onClick={() => { setFrame(null); ref.current?.play() }}>
            Play
          </button>
          <button className="btn" type="button" onClick={() => ref.current?.pause()}>
            Pause
          </button>
          <button className="btn" type="button" onClick={() => { setFrame(null); ref.current?.restart() }}>
            Restart
          </button>
          <label style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 12 }}>
            Frame
            <input
              type="range"
              min={0}
              max={totalFrames - 1}
              value={frame ?? 0}
              style={{ width: 100 }}
              onChange={(e) => setFrame(Number(e.target.value))}
            />
            <span className="num">{frame ?? '—'}</span>
          </label>
        </div>
      )}
    </div>
  )
}

export default function AnimationsDevPage() {
  const { celebrate } = useRewards()

  return (
    <main style={{ padding: 24, maxWidth: 900, margin: '0 auto' }}>
      <h1 style={{ marginBottom: 24 }}>Dev — Animations</h1>

      <section style={{ marginBottom: 32 }}>
        <h2 style={{ marginBottom: 12 }}>Célébrations</h2>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
          <button className="btn btn-primary" type="button"
            onClick={() => celebrate({ type: 'badge', niveau: 'DEBUTANT', xp: 50 })}>
            Badge Débutant
          </button>
          <button className="btn btn-primary" type="button"
            onClick={() => celebrate({ type: 'badge', niveau: 'INTERMEDIAIRE', xp: 100 })}>
            Badge Intermédiaire
          </button>
          <button className="btn btn-primary" type="button"
            onClick={() => celebrate({ type: 'badge', niveau: 'EXPERT', xp: 200 })}>
            Badge Expert
          </button>
          <button className="btn" type="button"
            onClick={() => celebrate({ type: 'capital', montant: 500, nouveau_solde: 1500, motif: 'Palier 1 atteint' })}>
            Capital 500 €
          </button>
          <button className="btn" type="button"
            onClick={() => celebrate({ type: 'streak', jours: 5 })}>
            Streak 5 jours
          </button>
          <button className="btn" type="button"
            onClick={() => celebrate({ type: 'streak', jours: 1 })}>
            Streak 1 jour
          </button>
          <button className="btn" type="button"
            onClick={() => celebrate({ type: 'rank', rang: 'TRADER' })}>
            Rang Trader
          </button>
          <button className="btn" type="button"
            onClick={() => celebrate({ type: 'rank', rang: 'STRATEGE' })}>
            Rang Stratège
          </button>
          <button className="btn" type="button"
            onClick={() => celebrate({ type: 'xp', xp: 30, source: 'Leçon terminée' })}>
            XP Toast +30
          </button>
          <button className="btn" type="button"
            onClick={() => {
              celebrate({ type: 'xp', xp: 15, source: 'Quiz' })
              celebrate({ type: 'badge', niveau: 'DEBUTANT', xp: 50 })
              celebrate({ type: 'capital', montant: 250, nouveau_solde: 1250, motif: 'Test file' })
            }}>
            File 3 récompenses
          </button>
        </div>
      </section>

      <section style={{ marginBottom: 32 }}>
        <h2 style={{ marginBottom: 12 }}>Sprites animés</h2>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(220px, 1fr))', gap: 12 }}>
          {SHEET_KEYS.map((k) => <SpritePlayer key={k} spriteKey={k} />)}
        </div>
      </section>

      <section>
        <h2 style={{ marginBottom: 12 }}>Sprites statiques</h2>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))', gap: 12 }}>
          {STATIC_KEYS.map((k) => <SpritePlayer key={k} spriteKey={k} />)}
        </div>
      </section>
    </main>
  )
}
