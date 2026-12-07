import { useCallback, useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import useRewards from '../../animations/rewards/useRewards'
import useToast from '../../components/ui/useToast'
import { extractError } from '../../api/errors'
import { completeLecon, getApports, getLecon, verifyLeconStep } from '../../api/gamification'
import LessonLoadState from './LessonLoadState'
import LessonPlayView from './LessonPlayView'
import LessonResult from './LessonResult'
import { formatCorrection, initialAnswer } from './steps/stepUtils'
import { isAnswerValid, isLessonLockError, questionIndexes } from './lessonSessionUtils'
import useLessonKeyboard from './useLessonKeyboard'
import './lesson.css'

const PRAISE = ['Exact !', 'Bien vu !', 'Bonne réponse !', 'Tu as compris !']

export default function LessonPlayer() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { showToast } = useToast()
  const { celebrate } = useRewards()
  const [reloadKey, setReloadKey] = useState(0)
  const [loading, setLoading] = useState(true)
  const [pageError, setPageError] = useState('')
  const [lesson, setLesson] = useState(null)
  const [intro, setIntro] = useState(null)
  const [started, setStarted] = useState(false)
  const [sequence, setSequence] = useState([])
  const [cursor, setCursor] = useState(0)
  const [hearts, setHearts] = useState(3)
  const [combo, setCombo] = useState(0)
  const [drafts, setDrafts] = useState({})
  const [answers, setAnswers] = useState({})
  const [correctSteps, setCorrectSteps] = useState(new Set())
  const [retryUsed, setRetryUsed] = useState(new Set())
  const [feedback, setFeedback] = useState(null)
  const [busy, setBusy] = useState(false)
  const [screen, setScreen] = useState('play')
  const [confirmExit, setConfirmExit] = useState(false)
  const [result, setResult] = useState(null)
  const currentStepIndex = sequence[cursor]
  const currentStep = lesson?.etapes?.[currentStepIndex]
  const currentAnswer = currentStep
    ? (Object.prototype.hasOwnProperty.call(drafts, currentStepIndex) ? drafts[currentStepIndex] : initialAnswer(currentStep))
    : null
  const progress = sequence.length ? cursor / sequence.length : 0

  useEffect(() => {
    let active = true
    Promise.resolve().then(() => {
      if (!active) return null
      setLoading(true)
      setPageError('')
      const lessonId = Number(id)
      if (!Number.isInteger(lessonId) || lessonId < 1) {
        setPageError('Cette leçon est introuvable.')
        setLoading(false)
        return null
      }
      return getLecon(lessonId)
    }).then((data) => {
      if (!data) return
      if (!active) return
      const hasIntro = data.boss && data.etapes[0]?.type === 'carte'
      setLesson(data)
      setIntro(hasIntro ? data.etapes[0] : null)
      setSequence(data.etapes.map((_, index) => index).filter((index) => !hasIntro || index !== 0))
      setStarted(!hasIntro)
      setLoading(false)
    }).catch((error) => {
      if (!active) return
      if (isLessonLockError(error) || error?.response?.status === 400) {
        showToast('Cette leçon n’est pas accessible pour le moment. Retour à la carte.', 'info')
        navigate('/learn', { replace: true })
        return
      }
      setPageError(extractError(error))
      setLoading(false)
    })
    return () => { active = false }
  }, [id, navigate, reloadKey, showToast])

  const returnToMap = useCallback(() => navigate('/learn', { replace: true }), [navigate])

  const finishLesson = useCallback(async () => {
    if (!lesson || busy) return
    setBusy(true)
    try {
      const response = await completeLecon(lesson.id, answers)
      const indices = questionIndexes(lesson)
      const missed = indices
        .filter((index) => !correctSteps.has(index))
        .map((index) => {
          const resultPosition = indices.indexOf(index)
          const explanation = response.explications?.[resultPosition]
          const step = lesson.etapes[index]
          return {
            enonce: explanation?.enonce || step.enonce || step.contexte || 'Question',
            correction: formatCorrection(step, explanation?.bonne_reponse),
            explication: explanation?.explication || '',
          }
        })
      const stars = Math.max(1, hearts)
      setResult({
        passed: true,
        score: response.score ?? correctSteps.size,
        total: response.total ?? indices.length,
        xp: response.xp_gagne,
        stars,
        missed,
      })
      setScreen('result')
      for (const badge of response.nouveaux_badges ?? []) {
        celebrate({ type: 'badge', niveau: badge.code, xp: badge.xp ?? badge.xp_reward ?? 0 })
      }
      try {
        const apports = await getApports()
        setResult((current) => ({ ...current, chest: apports.some((palier) => palier.eligible) }))
      } catch (error) {
        showToast(`Le palier de capital n’a pas pu être vérifié : ${extractError(error)}`, 'error')
      }
    } catch (error) {
      const message = extractError(error)
      if (error?.response?.status === 400 && /score insuffisant/i.test(message)) {
        const indices = questionIndexes(lesson)
        setResult({
          passed: false,
          score: correctSteps.size,
          total: indices.length,
          seuil: lesson.seuil,
          xp: 0,
          stars: 0,
          missed: [],
        })
        setScreen('result')
      } else if (isLessonLockError(error) || error?.response?.status === 400) {
        showToast('Cette leçon n’est plus accessible. Retour à la carte.', 'info')
        navigate('/learn', { replace: true })
      } else {
        showToast(message, 'error')
      }
    } finally {
      setBusy(false)
    }
  }, [answers, busy, celebrate, correctSteps, hearts, lesson, navigate, showToast])

  const advance = useCallback(async () => {
    setFeedback(null)
    if (feedback && hearts <= 0) {
      setScreen('hearts')
      return
    }
    if (cursor + 1 < sequence.length) {
      setCursor((position) => position + 1)
      return
    }
    await finishLesson()
  }, [cursor, feedback, finishLesson, hearts, sequence.length])

  const verifyAnswer = useCallback(async () => {
    if (!lesson || !currentStep || busy || feedback || !isAnswerValid(currentStep, currentAnswer)) return
    setBusy(true)
    try {
      const response = await verifyLeconStep(lesson.id, currentStepIndex, currentAnswer)
      setAnswers((previous) => ({ ...previous, [currentStepIndex]: currentAnswer }))
      setFeedback({
        correct: response.correct,
        correction: response.correction,
        explication: response.explication,
        praise: PRAISE[(correctSteps.size + combo) % PRAISE.length],
      })
      if (response.correct) {
        setCorrectSteps((previous) => new Set(previous).add(currentStepIndex))
        setCombo((value) => value + 1)
      } else {
        setCorrectSteps((previous) => {
          const next = new Set(previous)
          next.delete(currentStepIndex)
          return next
        })
        setDrafts((previous) => ({ ...previous, [currentStepIndex]: initialAnswer(currentStep) }))
        setHearts((value) => Math.max(0, value - 1))
        setCombo(0)
        if (!retryUsed.has(currentStepIndex)) {
          setSequence((previous) => [...previous, currentStepIndex])
          setRetryUsed((previous) => new Set(previous).add(currentStepIndex))
        }
      }
    } catch (error) {
      if (isLessonLockError(error)) {
        showToast('Cette leçon est verrouillée. Retour à la carte.', 'info')
        navigate('/learn', { replace: true })
      } else {
        showToast(extractError(error), 'error')
      }
    } finally {
      setBusy(false)
    }
  }, [busy, combo, correctSteps.size, currentAnswer, currentStep, currentStepIndex, feedback, lesson, navigate, retryUsed, showToast])

  useLessonKeyboard({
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
  })

  function restart() {
    setSequence(lesson.etapes.map((_, index) => index).filter((index) => !intro || index !== 0))
    setCursor(0)
    setHearts(3)
    setCombo(0)
    setDrafts({})
    setAnswers({})
    setCorrectSteps(new Set())
    setRetryUsed(new Set())
    setFeedback(null)
    setResult(null)
    setScreen('play')
    setStarted(true)
  }

  function retryLoad() {
    setPageError('')
    setLoading(true)
    setReloadKey((key) => key + 1)
  }

  const hasProgress = cursor > 0 || Object.keys(answers).length > 0 || Boolean(intro && started)

  if (loading || pageError || !lesson) {
    return <LessonLoadState loading={loading} message={pageError} onRetry={retryLoad} onReturn={returnToMap} />
  }

  if (screen === 'result') {
    return (
      <main className="lesson-shell">
        <LessonResult
          {...result}
          boss={lesson.boss}
          world={lesson.parcours === 'DEBUTANT' ? 1 : lesson.parcours === 'INTERMEDIAIRE' ? 2 : 3}
          seuil={lesson.seuil}
          onReplay={restart}
          onReturn={returnToMap}
        />
      </main>
    )
  }

  return (
    <LessonPlayView
      lesson={lesson}
      sequence={sequence}
      cursor={cursor}
      progress={progress}
      hearts={hearts}
      combo={combo}
      intro={intro}
      started={started}
      screen={screen}
      currentStepIndex={currentStepIndex}
      step={currentStep}
      currentAnswer={currentAnswer}
      feedback={feedback}
      busy={busy}
      confirmExit={confirmExit}
      onExit={() => {
        if (hasProgress) setConfirmExit(true)
        else returnToMap()
      }}
      onStart={() => setStarted(true)}
      onRestart={restart}
      onDraftChange={(value) => setDrafts((previous) => ({ ...previous, [currentStepIndex]: value }))}
      onVerify={verifyAnswer}
      onAdvance={advance}
      onCancelExit={() => setConfirmExit(false)}
      onReturn={returnToMap}
    />
  )
}
