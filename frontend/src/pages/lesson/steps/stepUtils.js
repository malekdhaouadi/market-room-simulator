export const QUESTION_TYPES = new Set([
  'qcm',
  'vrai_faux',
  'calcul',
  'ordonner',
  'associer',
  'scenario',
])

export function initialAnswer(step) {
  if (step.type === 'ordonner') return step.elements.map((_, index) => index)
  if (step.type === 'associer') return []
  if (step.type === 'calcul') return ''
  return null
}

export function formatCorrection(step, correction) {
  if (step.type === 'qcm' || step.type === 'scenario') {
    return step.options[correction] ?? String(correction)
  }
  if (step.type === 'vrai_faux') return correction ? 'Vrai' : 'Faux'
  if (step.type === 'calcul') return `${correction} ${step.unite}`.trim()
  if (step.type === 'ordonner') {
    return correction.map((index) => step.elements[index]).join(' → ')
  }
  if (step.type === 'associer') {
    return correction.map(({ gauche, droite }) => `${gauche} → ${droite}`).join(' · ')
  }
  return String(correction ?? '')
}
