/**
 * /onboarding – placement quiz flow.
 *
 * Screens: intro → questions (10) → analysing → result
 *
 * Guard logic:
 *   • quiz_fait = true  → redirect to /learn
 *   • API 400 "déjà passé" → toast + redirect to /learn
 *   • "Passer pour l'instant" → /  (stays DEBUTANT, can retake from /learn)
 */
import { useEffect, useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { quizInit, quizSubmit, getProgress } from '../api/gamification'
import { extractError } from '../api/errors'
import useAuth from '../context/useAuth'
import useToast from '../components/ui/useToast'
import Skeleton from '../components/ui/Skeleton'
import VideoBackground from '../components/auth/VideoBackground'
import ObIntro from './onboarding/ObIntro'
import ObQuestion from './onboarding/ObQuestion'
import ObAnalysing, { MIN_DISPLAY_MS } from './onboarding/ObAnalysing'
import ObResult from './onboarding/ObResult'
import './onboarding.css'

const SCREEN = { LOADING: 0, INTRO: 1, QUESTION: 2, ANALYSING: 3, RESULT: 4 }

export default function Onboarding() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const { showToast } = useToast()

  const [screen, setScreen]       = useState(SCREEN.LOADING)
  const [questions, setQuestions] = useState([])
  const [answers, setAnswers]     = useState({})   // { [questionId]: optionIndex }
  const [qIndex, setQIndex]       = useState(0)
  const [leaving, setLeaving]     = useState(false)
  const [result, setResult]       = useState(null)
  const [alreadyDone, setAlreadyDone] = useState(false)

  // On mount: check progress then init quiz
  useEffect(() => {
    let cancelled = false
    async function bootstrap() {
      try {
        const prog = await getProgress()
        if (cancelled) return
        if (prog.quiz_fait) {
          setAlreadyDone(true)
          return
        }
        // Init quiz
        const data = await quizInit()
        if (cancelled) return
        if (data.deja_fait) {
          setAlreadyDone(true)
          return
        }
        setQuestions(data.questions)
        setScreen(SCREEN.INTRO)
      } catch (err) {
        if (cancelled) return
        const msg = extractError(err)
        // If 400 "déjà effectué" – quiz was done in another tab
        if (err?.response?.status === 400) {
          showToast('Quiz déjà passé.', 'info')
          navigate('/', { replace: true })
        } else {
          showToast(msg, 'error')
          navigate('/', { replace: true })
        }
      }
    }
    bootstrap()
    return () => { cancelled = true }
  }, [navigate, showToast])

  if (alreadyDone) {
    sessionStorage.setItem('kairo_quiz_checked', '1')
    return <Navigate to="/" replace />
  }

  // ── Helpers ────────────────────────────────────────────────────────
  const currentQ = questions[qIndex] ?? null

  function goToQuestion(newIndex) {
    if (leaving) return
    setLeaving(true)
    setTimeout(() => {
      setQIndex(newIndex)
      setLeaving(false)
    }, 250)
  }

  function handleSelect(optionIndex) {
    if (!currentQ) return
    setAnswers(prev => ({ ...prev, [currentQ.id]: optionIndex }))
  }

  function handleNext() {
    if (qIndex < questions.length - 1) {
      goToQuestion(qIndex + 1)
    } else {
      submitQuiz()
    }
  }

  function handleBack() {
    if (qIndex > 0) goToQuestion(qIndex - 1)
    else setScreen(SCREEN.INTRO)
  }

  async function submitQuiz() {
    setScreen(SCREEN.ANALYSING)
    const startedAt = Date.now()

    try {
      // Build reponses dict: { questionId: chosenIndex }
      const reponses = {}
      questions.forEach(q => {
        const chosen = answers[q.id]
        if (chosen !== undefined) reponses[q.id] = chosen
      })

      const data = await quizSubmit(reponses)

      // Guarantee MIN_DISPLAY_MS of the analysing screen
      const elapsed = Date.now() - startedAt
      const wait = Math.max(0, MIN_DISPLAY_MS - elapsed)
      await new Promise(r => setTimeout(r, wait))

      setResult(data)
      setScreen(SCREEN.RESULT)
    } catch (err) {
      const status = err?.response?.status
      if (status === 400) {
        showToast('Quiz déjà passé.', 'info')
        navigate('/', { replace: true })
      } else {
        showToast(extractError(err), 'error')
        navigate('/', { replace: true })
      }
    }
  }

  function handleFinish() {
    // Clear the session guard so the guard re-runs on next full load
    sessionStorage.removeItem('kairo_quiz_checked')
    navigate('/', { replace: true })
  }

  // ── Render ─────────────────────────────────────────────────────────
  return (
    <div className="ob-page">
      <VideoBackground src="/OnboardingBackgroundVideo.mp4" veil={0.3} />
      <div className="ob-card">
        {screen === SCREEN.LOADING && (
          <div style={{ width: '100%' }}>
            <Skeleton lines={4} />
          </div>
        )}

        {screen === SCREEN.INTRO && (
          <ObIntro onStart={() => setScreen(SCREEN.QUESTION)} />
        )}

        {screen === SCREEN.QUESTION && currentQ && (
          <ObQuestion
            question={currentQ}
            index={qIndex}
            total={questions.length}
            selected={answers[currentQ.id] ?? null}
            onSelect={handleSelect}
            onBack={qIndex === 0 ? null : handleBack}
            onNext={handleNext}
            leaving={leaving}
          />
        )}

        {screen === SCREEN.ANALYSING && (
          <ObAnalysing />
        )}

        {screen === SCREEN.RESULT && result && (
          <ObResult
            result={result}
            userId={user?.id}
            onFinish={handleFinish}
          />
        )}
      </div>
    </div>
  )
}
