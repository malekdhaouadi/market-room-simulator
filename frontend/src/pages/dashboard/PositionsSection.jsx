import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ShieldCheck, SlidersHorizontal } from 'lucide-react'
import { checkProtections, setProtection } from '../../api/portfolio'
import { extractError } from '../../api/errors'
import Badge from '../../components/ui/Badge'
import Card from '../../components/ui/Card'
import DataTable from '../../components/ui/DataTable'
import EmptyState from '../../components/ui/EmptyState'
import ErrorState from '../../components/ui/ErrorState'
import Pnl from '../../components/ui/Pnl'
import Skeleton from '../../components/ui/Skeleton'
import useToast from '../../components/ui/useToast'
import { formatMoney, formatNumber, formatPrice } from '../../utils/format'
import ProtectionModal from './ProtectionModal'

export default function PositionsSection({
  resource,
  includeClosed,
  onIncludeClosedChange,
  onRetry,
  onReload,
}) {
  const [selectedPosition, setSelectedPosition] = useState(null)
  const [checking, setChecking] = useState(false)
  const [autoCheck, setAutoCheck] = useState(false)
  const [checkError, setCheckError] = useState(null)
  const navigate = useNavigate()
  const { showToast } = useToast()

  const handleCheckProtections = useCallback(async (silent = false) => {
    setChecking(true)
    setCheckError(null)
    try {
      const result = await checkProtections()
      const total = result.closed_stop_loss + result.closed_take_profit
      if (!silent) {
        showToast(
          <>
            <span className="num">{formatNumber(total, 0)}</span>
            {' '}{total === 1 ? 'position clôturée' : 'positions clôturées'}
            {' (stop-loss : '}
            <span className="num">{formatNumber(result.closed_stop_loss, 0)}</span>
            {', take-profit : '}
            <span className="num">{formatNumber(result.closed_take_profit, 0)}</span>
            {')'}
          </>,
          'success',
        )
      }
      await onReload()
    } catch (error) {
      setCheckError(extractError(error))
    } finally {
      setChecking(false)
    }
  }, [onReload, showToast])

  useEffect(() => {
    if (!autoCheck) return undefined
    const timer = window.setInterval(() => handleCheckProtections(true), 60_000)
    return () => window.clearInterval(timer)
  }, [autoCheck, handleCheckProtections])

  async function handleProtectionSave(position, payload) {
    await setProtection(position.id, payload)
    showToast(`Protection mise à jour pour ${position.symbole}.`, 'success')
    await onRetry()
  }

  const columns = [
    {
      key: 'symbole',
      label: 'Symbole',
      render: (position) => (
        <span className="position-symbol-cell">
          <Link
            to={`/markets/${encodeURIComponent(position.symbole)}`}
            onClick={(event) => event.stopPropagation()}
          >
            {position.symbole}
          </Link>
          {(position.prix_source === 'prix_moyen' || position.prix_source === 'stale') && (
            <span title="La cotation est différée ou indisponible ; cette valeur est estimée.">
              <Badge variant="warn">Prix estimé</Badge>
            </span>
          )}
        </span>
      ),
    },
    { key: 'nom', label: 'Nom' },
    {
      key: 'quantite',
      label: 'Quantité',
      numeric: true,
      render: (position) => <span className="num">{formatNumber(position.quantite, 4)}</span>,
    },
    {
      key: 'prix_moyen',
      label: 'Prix moyen',
      numeric: true,
      render: (position) => <span className="num">{formatPrice(position.symbole, position.prix_moyen)}</span>,
    },
    {
      key: 'prix_actuel',
      label: 'Prix actuel',
      numeric: true,
      render: (position) => <span className="num">{formatPrice(position.symbole, position.prix_actuel)}</span>,
    },
    {
      key: 'valeur',
      label: 'Valeur',
      numeric: true,
      render: (position) => <span className="num">{formatMoney(position.valeur, 'EUR')}</span>,
    },
    {
      key: 'plus_value',
      label: 'Plus-value',
      numeric: true,
      render: (position) => <Pnl value={position.plus_value} currency="EUR" />,
    },
    {
      key: 'plus_value_pct',
      label: 'Plus-value %',
      numeric: true,
      render: (position) => <Pnl value={position.plus_value_pct} percent />,
    },
    {
      key: 'stop_loss',
      label: 'Stop-loss',
      numeric: true,
      render: (position) => (
        <span className="num">{formatPrice(position.symbole, position.stop_loss)}</span>
      ),
    },
    {
      key: 'take_profit',
      label: 'Take-profit',
      numeric: true,
      render: (position) => (
        <span className="num">{formatPrice(position.symbole, position.take_profit)}</span>
      ),
    },
    {
      key: 'ouverte',
      label: 'Statut',
      sortable: false,
      render: (position) => (
        <Badge variant={position.ouverte ? 'info' : 'neutre'}>
          {position.ouverte ? 'Ouverte' : 'Fermée'}
        </Badge>
      ),
    },
    {
      key: 'protection',
      label: 'Protection',
      sortable: false,
      render: (position) => position.ouverte ? (
        <button
          type="button"
          className="btn btn-ghost position-protection-button"
          onClick={(event) => {
            event.stopPropagation()
            setSelectedPosition(position)
          }}
        >
          <SlidersHorizontal size={14} aria-hidden="true" />
          Protection
        </button>
      ) : '—',
    },
  ]

  return (
    <>
      <Card
        title="Positions"
        actions={(
          <div className="positions-actions">
            <label className="include-closed">
              <input
                type="checkbox"
                checked={includeClosed}
                onChange={(event) => onIncludeClosedChange(event.target.checked)}
              />
              <span>Afficher les positions fermées</span>
            </label>
            <label className="include-closed">
              <input
                type="checkbox"
                checked={autoCheck}
                onChange={(event) => setAutoCheck(event.target.checked)}
              />
              <span>Vérification automatique toutes les <span className="num">60</span> s</span>
            </label>
            <button
              type="button"
              className="btn btn-ghost"
              onClick={handleCheckProtections}
              disabled={checking}
            >
              <ShieldCheck size={15} aria-hidden="true" />
              {checking ? 'Vérification…' : 'Vérifier stop-loss / take-profit'}
            </button>
          </div>
        )}
      >
        {checkError && <ErrorState message={checkError} onRetry={handleCheckProtections} />}
        {resource.loading && <Skeleton lines={7} />}
        {resource.error && <ErrorState message={resource.error} onRetry={onRetry} />}
        {!resource.loading && !resource.error && (resource.data || []).length === 0 && (
          <EmptyState
            title="Aucune position dans le portefeuille"
            description="Explorez les marchés pour commencer une simulation."
            action={<Link className="btn btn-primary" to="/markets">Explorer les marchés</Link>}
          />
        )}
        {!resource.loading && !resource.error && resource.data?.length > 0 && (
          <DataTable
            columns={columns}
            rows={resource.data}
            onRowClick={(position) => navigate(`/markets/${encodeURIComponent(position.symbole)}`)}
          />
        )}
      </Card>
      <ProtectionModal
        key={selectedPosition?.id ?? 'closed'}
        position={selectedPosition}
        onClose={() => setSelectedPosition(null)}
        onSave={handleProtectionSave}
      />
    </>
  )
}
