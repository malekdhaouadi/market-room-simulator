/**
 * AvatarPicker – grid of the 4 static avatar sprites.
 * Props:
 *   value       string | null  – currently selected key
 *   onChange    (key) => void
 *   size        number          – pixel size of each avatar (default 80)
 */
import manifest from '../../animations/sprites.manifest.json'
import './AvatarPicker.css'

const AVATARS = [
  { key: 'avatar-bull',     label: 'Taureau' },
  { key: 'avatar-bear',     label: 'Ours'    },
  { key: 'avatar-analyst',  label: 'Analyste'},
  { key: 'avatar-ai',       label: 'IA'      },
]

export default function AvatarPicker({ value, onChange, size = 80 }) {
  return (
    <div className="avatar-picker" role="radiogroup" aria-label="Choisir un avatar">
      {AVATARS.map(({ key, label }) => {
        const entry = manifest[key]
        const selected = value === key
        return (
          <button
            key={key}
            type="button"
            role="radio"
            aria-checked={selected}
            aria-label={label}
            className={`avatar-pick-btn${selected ? ' is-selected' : ''}`}
            onClick={() => onChange(key)}
            style={{ '--ap-size': `${size}px` }}
          >
            {entry && (
              <img
                src={entry.src}
                alt={label}
                width={size}
                height={size}
                style={{ objectFit: 'contain' }}
              />
            )}
            <span className="avatar-pick-label">{label}</span>
          </button>
        )
      })}
    </div>
  )
}
