import { Check, X } from 'lucide-react'

export default function VraiFauxStep({ step, value, onChange }) {
  return (
    <div className="lesson-step-body">
      <h1>{step.enonce}</h1>
      <div className="lesson-binary-options" role="group" aria-label="Vrai ou faux">
        <button
          type="button"
          className={`lesson-option${value === true ? ' is-selected' : ''}`}
          aria-pressed={value === true}
          onClick={() => onChange(true)}
        >
          <Check size={20} aria-hidden="true" />
          Vrai
        </button>
        <button
          type="button"
          className={`lesson-option${value === false ? ' is-selected' : ''}`}
          aria-pressed={value === false}
          onClick={() => onChange(false)}
        >
          <X size={20} aria-hidden="true" />
          Faux
        </button>
      </div>
    </div>
  )
}
