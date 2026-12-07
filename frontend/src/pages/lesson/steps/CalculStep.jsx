export default function CalculStep({ step, value, onChange }) {
  return (
    <div className="lesson-step-body">
      <label className="lesson-field-label" htmlFor="lesson-calculation">{step.enonce}</label>
      <p className="lesson-hint">{step.indice}</p>
      <div className="lesson-number-field">
        <input
          id="lesson-calculation"
          type="text"
          inputMode="decimal"
          autoComplete="off"
          value={value}
          onChange={(event) => onChange(event.target.value)}
          aria-label={`Réponse numérique en ${step.unite}`}
        />
        <span>{step.unite}</span>
      </div>
    </div>
  )
}
