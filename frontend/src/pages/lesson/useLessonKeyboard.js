import { useEffect } from 'react'
import { isAnswerValid } from './lessonSessionUtils'

export default function useLessonKeyboard({
  screen,
  started,
  currentStep,
  currentAnswer,
  currentStepIndex,
  feedback,
  confirmExit,
  advance,
  verifyAnswer,
  setConfirmExit,
  setDrafts,
}) {
  useEffect(() => {
    function handleKeyDown(event) {
      if (screen !== 'play' || !started || !currentStep) return
      const target = event.target
      const isField = target instanceof HTMLElement
        && target.matches('input, textarea, select, [contenteditable="true"]')
      const button = target instanceof HTMLElement ? target.closest('button') : null
      if (confirmExit) {
        if (event.key === 'Escape') setConfirmExit(false)
        return
      }
      if (/^[1-4]$/.test(event.key) && !isField && ['qcm', 'scenario'].includes(currentStep.type) && !feedback) {
        const optionIndex = Number(event.key) - 1
        if (optionIndex < currentStep.options.length) {
          setDrafts((previous) => ({ ...previous, [currentStepIndex]: optionIndex }))
        }
      }
      if (event.key === 'Enter' && button?.classList.contains('lesson-option')) {
        if (feedback || isAnswerValid(currentStep, currentAnswer)) {
          event.preventDefault()
          if (feedback) advance()
          else verifyAnswer()
        }
        return
      }
      if (event.key === 'Enter' && !button) {
        event.preventDefault()
        if (feedback || currentStep.type === 'carte') advance()
        else verifyAnswer()
      }
    }

    document.addEventListener('keydown', handleKeyDown)
    return () => document.removeEventListener('keydown', handleKeyDown)
  }, [
    advance,
    confirmExit,
    currentAnswer,
    currentStep,
    currentStepIndex,
    feedback,
    screen,
    setConfirmExit,
    setDrafts,
    started,
    verifyAnswer,
  ])
}
