import { QUESTION_TYPES } from './steps/stepUtils'

export function isLessonLockError(error) {
  const status = error?.response?.status
  const detail = error?.response?.data?.detail
  return status === 403
    || (status === 400 && /précédente|verrouill|prérequis|termine d'abord/i.test(String(detail ?? '')))
}

export function isAnswerValid(step, answer) {
  if (!step) return false
  if (step.type === 'qcm' || step.type === 'scenario') {
    return Number.isInteger(answer) && answer >= 0 && answer < step.options.length
  }
  if (step.type === 'vrai_faux') return typeof answer === 'boolean'
  if (step.type === 'calcul') return /^-?(?:\d+(?:[.,]\d*)?|[.,]\d+)$/.test(String(answer).trim())
  if (step.type === 'ordonner') return answer.length === step.elements.length
  if (step.type === 'associer') return answer.length === step.gauches.length
  return false
}

export function questionIndexes(lesson) {
  return lesson.etapes.reduce((indices, step, index) => {
    if (QUESTION_TYPES.has(step.type)) indices.push(index)
    return indices
  }, [])
}
