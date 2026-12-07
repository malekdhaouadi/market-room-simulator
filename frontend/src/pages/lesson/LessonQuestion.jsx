import AssocierStep from './steps/AssocierStep'
import CalculStep from './steps/CalculStep'
import OrdonnerStep from './steps/OrdonnerStep'
import QcmStep from './steps/QcmStep'
import ScenarioStep from './steps/ScenarioStep'
import VraiFauxStep from './steps/VraiFauxStep'

const COMPONENTS = {
  qcm: QcmStep,
  vrai_faux: VraiFauxStep,
  calcul: CalculStep,
  ordonner: OrdonnerStep,
  associer: AssocierStep,
  scenario: ScenarioStep,
}

export default function LessonQuestion({ step, value, onChange }) {
  const Step = COMPONENTS[step.type]
  return <Step step={step} value={value} onChange={onChange} />
}
