import { Check } from 'lucide-react'

export default function QcmStep({ step, value, onChange }) {
  return (
    <div className="lesson-step-body">
      <h1>{step.enonce}</h1>
      {step.visuel && <p className="lesson-chart-hint">Observe le graphique avant de répondre.</p>}
      <div className="lesson-options" role="group" aria-label="Choisir une réponse">
        {step.options.map((option, index) => (
          <button
            type="button"
            className={`lesson-option${value === index ? ' is-selected' : ''}`}
            aria-pressed={value === index}
            key={`${index}-${option}`}
            onClick={() => onChange(index)}
          >
            <span className="lesson-option-number">{index + 1}</span>
            <span>{option}</span>
            {value === index && <Check size={18} aria-hidden="true" />}
          </button>
        ))}
      </div>
    </div>
  )
}
