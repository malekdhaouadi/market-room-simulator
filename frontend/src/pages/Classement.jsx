import { useEffect, useState } from 'react'
import { getLeaderboard } from '../api/gamification'
import CountUp from '../animations/CountUp'
import SpriteAnimation from '../animations/SpriteAnimation'
import Card from '../components/ui/Card'
import ErrorState from '../components/ui/ErrorState'
import Skeleton from '../components/ui/Skeleton'
import useAuth from '../context/useAuth'
import './classement.css'

const AVATAR_BY_RANK = {
  1: 'avatar-bull',
  2: 'avatar-bear',
  3: 'avatar-analyst',
}

const BADGE_BY_NIVEAU = {
  DEBUTANT: 'badge-debutant',
  INTERMEDIAIRE: 'badge-intermediaire',
  EXPERT: 'badge-expert',
}

function loadLeaderboard() {
  return getLeaderboard()
}

function PodiumEntry({ entry, delay }) {
  return (
    <div
      className={`podium-entry${entry.rang === 1 ? ' podium-gold' : ''}`}
      style={{ animationDelay: `${delay}ms` }}
    >
      <SpriteAnimation
        sprite={AVATAR_BY_RANK[entry.rang] ?? 'avatar-analyst'}
        frame={0}
        size={64}
        alt=""
      />
      <span className="podium-rank num">{entry.rang}</span>
      <span className="podium-prenom">{entry.prenom}</span>
      <span className="podium-xp num">
        <CountUp to={entry.xp_total} digits={0} /> XP
      </span>
    </div>
  )
}

export default function Classement() {
  const { user } = useAuth()
  const [entries, setEntries] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const fetchData = () => {
    setLoading(true)
    setError('')
    loadLeaderboard().then(
      (data) => {
        setEntries(data)
        setLoading(false)
      },
      (err) => {
        setError(err?.message ?? 'Erreur lors du chargement du classement.')
        setLoading(false)
      },
    )
  }

  useEffect(() => {
    const timer = window.setTimeout(fetchData, 0)
    return () => window.clearTimeout(timer)
  }, [])

  const firstName = user?.nom?.trim().split(/\s+/)[0]
  const podium = entries.slice(0, 3)
  const rest = entries.slice(3, 20)

  return (
    <div className="classement-page">
      <Card title="Classement">
        {loading && <Skeleton lines={6} />}
        {error && <ErrorState message={error} onRetry={fetchData} />}
        {!loading && !error && (
          <>
            <div className="podium">
              {podium.map((entry, i) => (
                <PodiumEntry key={entry.rang} entry={entry} delay={i * 60} />
              ))}
            </div>

            {rest.length > 0 && (
              <table className="leaderboard-table">
                <thead>
                  <tr>
                    <th>Rang</th>
                    <th>Niveau</th>
                    <th>Prénom</th>
                    <th style={{ textAlign: 'right' }}>XP</th>
                  </tr>
                </thead>
                <tbody>
                  {rest.map((entry, i) => {
                    const isCurrent = firstName && entry.prenom === firstName
                    const badgeSprite = BADGE_BY_NIVEAU[entry.niveau] ?? 'badge-debutant'
                    return (
                      <tr
                        key={entry.rang}
                        className={`leaderboard-row${isCurrent ? ' is-current-user' : ''}`}
                        style={{ animationDelay: `${i * 30}ms` }}
                      >
                        <td className="num">{entry.rang}</td>
                        <td>
                          <SpriteAnimation sprite={badgeSprite} mode="hold" frame={8} size={28} alt={entry.niveau} />
                        </td>
                        <td>{entry.prenom}</td>
                        <td style={{ textAlign: 'right' }} className="num">
                          <CountUp to={entry.xp_total} digits={0} /> XP
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            )}

            <p className="leaderboard-note">
              Le classement est établi par XP total. Un classement de performance et hebdomadaire est prévu.
            </p>
          </>
        )}
      </Card>
    </div>
  )
}
