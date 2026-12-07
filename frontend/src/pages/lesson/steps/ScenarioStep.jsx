import QcmStep from './QcmStep'

export default function ScenarioStep({ step, value, onChange }) {
  return (
    <div className="lesson-step-body">
      <div className="lesson-scenario-context">
        <span>Situation</span>
        <p>{step.contexte}</p>
      </div>
      <QcmStep step={step} value={value} onChange={onChange} />
    </div>
  )
}
