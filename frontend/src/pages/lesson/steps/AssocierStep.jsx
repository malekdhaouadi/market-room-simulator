import { Link2, RotateCcw, X } from 'lucide-react'
import { useState } from 'react'

export default function AssocierStep({ step, value, onChange }) {
  const [pickedLeft, setPickedLeft] = useState(null)
  const [pickedRight, setPickedRight] = useState(null)
  const usedLeft = new Set(value.map((pair) => pair.gauche))
  const usedRight = new Set(value.map((pair) => pair.droite))

  function pairItems(left, right) {
    if (usedLeft.has(left) || usedRight.has(right)) return
    onChange([...value, { gauche: left, droite: right }])
    setPickedLeft(null)
    setPickedRight(null)
  }

  function chooseLeft(left) {
    setPickedLeft(left)
    if (pickedRight !== null) pairItems(left, pickedRight)
  }

  function chooseRight(right) {
    setPickedRight(right)
    if (pickedLeft !== null) pairItems(pickedLeft, right)
  }

  function removePair(left) {
    onChange(value.filter((pair) => pair.gauche !== left))
  }

  return (
    <div className="lesson-step-body">
      <h1>{step.enonce}</h1>
      <div className="lesson-match-columns">
        <div className="lesson-match-list" role="group" aria-label="Éléments à associer">
          {step.gauches.map((item) => (
            <button
              type="button"
              key={item}
              disabled={usedLeft.has(item)}
              aria-pressed={pickedLeft === item}
              className={`lesson-option${pickedLeft === item ? ' is-selected' : ''}`}
              onClick={() => chooseLeft(item)}
            >
              {item}
            </button>
          ))}
        </div>
        <Link2 className="lesson-match-icon" size={20} aria-hidden="true" />
        <div className="lesson-match-list" role="group" aria-label="Correspondances possibles">
          {step.droites.map((item) => (
            <button
              type="button"
              key={item}
              disabled={usedRight.has(item)}
              aria-pressed={pickedRight === item}
              className={`lesson-option${pickedRight === item ? ' is-selected' : ''}`}
              onClick={() => chooseRight(item)}
            >
              {item}
            </button>
          ))}
        </div>
      </div>
      {value.length > 0 && (
        <ul className="lesson-match-pairs" aria-label="Associations choisies">
          {value.map(({ gauche, droite }) => (
            <li key={gauche}>
              <span>{gauche} → {droite}</span>
              <button
                type="button"
                className="icon-button"
                aria-label={`Retirer l'association ${gauche}`}
                onClick={() => removePair(gauche)}
              >
                <X size={15} aria-hidden="true" />
              </button>
            </li>
          ))}
        </ul>
      )}
      <button
        type="button"
        className="btn btn-ghost lesson-reset-match"
        disabled={value.length === 0}
        onClick={() => {
          onChange([])
          setPickedLeft(null)
          setPickedRight(null)
        }}
      >
        <RotateCcw size={14} aria-hidden="true" />
        Recommencer les associations
      </button>
    </div>
  )
}
