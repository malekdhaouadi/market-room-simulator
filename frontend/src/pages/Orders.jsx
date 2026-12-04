import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Info } from 'lucide-react'
import { Link } from 'react-router-dom'
import * as ordersApi from '../api/orders'
import { extractError } from '../api/errors'
import Badge from '../components/ui/Badge'
import Card from '../components/ui/Card'
import ConfirmDialog from '../components/ui/ConfirmDialog'
import DataTable from '../components/ui/DataTable'
import EmptyState from '../components/ui/EmptyState'
import ErrorState from '../components/ui/ErrorState'
import Segmented from '../components/ui/Segmented'
import Skeleton from '../components/ui/Skeleton'
import useToast from '../components/ui/useToast'
import { formatDateTime, formatMoney, formatNumber, formatPrice } from '../utils/format'
import OrdersStats from './orders/OrdersStats'
import './orders.css'

const filters = [
  { value: 'TOUS', label: 'Tous' },
  { value: 'EXECUTE', label: 'Exécutés' },
  { value: 'EN_ATTENTE', label: 'En attente' },
  { value: 'REJETE', label: 'Rejetés' },
  { value: 'ANNULE', label: 'Annulés' },
]

const statuses = {
  EXECUTE: { label: 'Exécuté', variant: 'gain' },
  EN_ATTENTE: { label: 'En attente', variant: 'warn' },
  REJETE: { label: 'Rejeté', variant: 'loss' },
  ANNULE: { label: 'Annulé', variant: 'neutre' },
}

const initialResource = { data: null, summary: null, loading: true, error: '' }

function csvCell(value) {
  return `"${String(value ?? '').replace(/"/g, '""')}"`
}

function downloadOrdersCsv(orders) {
  const rows = [
    ['Date et heure', 'Symbole', 'Sens', 'Type', 'Quantité', 'Prix limite', 'Prix d’exécution', 'Frais (EUR)', 'Statut'],
    ...orders.map((order) => [
      formatDateTime(order.date_creation),
      order.symbole,
      order.sens === 'ACHAT' ? 'Achat' : 'Vente',
      order.type === 'MARCHE' ? 'Marché' : 'Limite',
      formatNumber(order.quantite, 4),
      order.prix_limite === null ? '—' : formatPrice(order.symbole, order.prix_limite),
      order.prix_execution === null ? '—' : formatPrice(order.symbole, order.prix_execution),
      order.frais === null ? '—' : formatMoney(order.frais, 'EUR'),
      statuses[order.statut]?.label || order.statut,
    ]),
  ]
  const csv = `\uFEFF${rows.map((row) => row.map(csvCell).join(';')).join('\r\n')}`
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  const date = new Intl.DateTimeFormat('fr-CA', {
    timeZone: 'Europe/Paris',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).format(new Date())
  link.href = url
  link.download = `kairo-ordres-${date}.csv`
  document.body.appendChild(link)
  link.click()
  link.remove()
  window.setTimeout(() => URL.revokeObjectURL(url), 0)
}

export default function Orders() {
  const [resource, setResource] = useState(initialResource)
  const [filter, setFilter] = useState('TOUS')
  const [autoRefresh, setAutoRefresh] = useState(false)
  const [checking, setChecking] = useState(false)
  const [canceling, setCanceling] = useState(false)
  const [selectedOrder, setSelectedOrder] = useState(null)
  const checkInFlight = useRef(false)
  const { showToast } = useToast()

  const loadOrders = useCallback(async () => {
    setResource((current) => ({ ...current, loading: true, error: '' }))
    try {
      const visibleOrdersRequest = ordersApi.list(filter === 'TOUS' ? undefined : filter)
      const summaryOrdersRequest = filter === 'TOUS' ? visibleOrdersRequest : ordersApi.list()
      const [data, summary] = await Promise.all([visibleOrdersRequest, summaryOrdersRequest])
      setResource({ data, summary, loading: false, error: '' })
    } catch (error) {
      setResource((current) => ({
        ...current,
        loading: false,
        error: extractError(error),
      }))
    }
  }, [filter])

  useEffect(() => {
    const timer = window.setTimeout(() => void loadOrders(), 0)
    return () => window.clearTimeout(timer)
  }, [loadOrders])

  const refreshPendingOrders = useCallback(async () => {
    if (checkInFlight.current) return
    checkInFlight.current = true
    setChecking(true)
    try {
      const result = await ordersApi.checkPending()
      await loadOrders()
      showToast(
        `${formatNumber(result.executed, 0)} exécuté(s), ${formatNumber(result.cancelled, 0)} annulé(s), ${formatNumber(result.still_pending, 0)} toujours en attente`,
        'success',
      )
    } catch (error) {
      showToast(extractError(error), 'error')
    } finally {
      checkInFlight.current = false
      setChecking(false)
    }
  }, [loadOrders, showToast])

  useEffect(() => {
    if (!autoRefresh) return undefined
    const timer = window.setInterval(() => {
      if (document.visibilityState === 'visible') void refreshPendingOrders()
    }, 60_000)
    return () => window.clearInterval(timer)
  }, [autoRefresh, refreshPendingOrders])

  async function cancelSelectedOrder() {
    if (!selectedOrder || canceling) return
    setCanceling(true)
    try {
      await ordersApi.cancel(selectedOrder.id)
      setSelectedOrder(null)
      showToast('Ordre annulé.', 'success')
      await loadOrders()
    } catch (error) {
      showToast(extractError(error), 'error')
    } finally {
      setCanceling(false)
    }
  }

  const columns = useMemo(() => [
    {
      key: 'date_creation',
      label: 'Date et heure',
      sortValue: (order) => new Date(order.date_creation).getTime(),
      render: (order) => <span className="num">{formatDateTime(order.date_creation)}</span>,
    },
    {
      key: 'symbole',
      label: 'Symbole',
      render: (order) => <Link to={`/markets/${encodeURIComponent(order.symbole)}`}>{order.symbole}</Link>,
    },
    {
      key: 'sens',
      label: 'Sens',
      render: (order) => <Badge variant={order.sens === 'ACHAT' ? 'info' : 'neutre'}>{order.sens === 'ACHAT' ? 'Achat' : 'Vente'}</Badge>,
    },
    {
      key: 'type',
      label: 'Type',
      render: (order) => order.type === 'MARCHE' ? 'Marché' : 'Limite',
    },
    {
      key: 'quantite',
      label: 'Quantité',
      numeric: true,
      render: (order) => <span className="num">{formatNumber(order.quantite, 4)}</span>,
    },
    {
      key: 'prix_limite',
      label: 'Prix limite',
      numeric: true,
      render: (order) => <span className="num">{order.prix_limite === null ? '—' : formatPrice(order.symbole, order.prix_limite)}</span>,
    },
    {
      key: 'prix_execution',
      label: 'Prix d’exécution',
      numeric: true,
      render: (order) => <span className="num">{order.prix_execution === null ? '—' : formatPrice(order.symbole, order.prix_execution)}</span>,
    },
    {
      key: 'frais',
      label: 'Frais',
      numeric: true,
      render: (order) => <span className="num">{order.frais === null ? '—' : formatMoney(order.frais, 'EUR')}</span>,
    },
    {
      key: 'statut',
      label: 'Statut',
      render: (order) => {
        const status = statuses[order.statut] || { label: order.statut, variant: 'neutre' }
        return <Badge variant={status.variant}>{status.label}</Badge>
      },
    },
    {
      key: 'action',
      label: 'Action',
      sortable: false,
      render: (order) => order.statut === 'EN_ATTENTE' ? (
        <button className="btn btn-danger btn-small" type="button" onClick={() => setSelectedOrder(order)}>
          Annuler
        </button>
      ) : '—',
    },
  ], [])

  const orders = resource.data || []

  return (
    <div className="orders-page">
      <div className="orders-toolbar">
        <div className="orders-actions">
          <button className="btn btn-primary" type="button" disabled={checking} onClick={refreshPendingOrders}>
            {checking ? 'Actualisation en cours…' : 'Actualiser les ordres en attente'}
          </button>
          <button
            className="btn btn-ghost"
            type="button"
            disabled={resource.loading || orders.length === 0}
            onClick={() => downloadOrdersCsv(orders)}
          >
            Exporter en CSV
          </button>
        </div>
        <label className="orders-auto-refresh">
          <input type="checkbox" checked={autoRefresh} onChange={(event) => setAutoRefresh(event.target.checked)} />
          <span>Actualisation automatique (<span className="num">60</span> s)</span>
        </label>
      </div>

      <OrdersStats resource={resource} onRetry={loadOrders} />

      <div className="orders-filter">
        <span className="orders-filter-label">Statut</span>
        <Segmented options={filters} value={filter} onChange={setFilter} label="Filtrer les ordres par statut" />
        <span
          className="orders-status-hint"
          title="Un ordre refusé pour fonds insuffisants est conservé dans l’historique avec le statut Rejeté."
          aria-label="Un ordre refusé pour fonds insuffisants est conservé avec le statut Rejeté."
          role="note"
          tabIndex={0}
        >
          <Info size={18} aria-hidden="true" />
          <Info size={18} aria-hidden="true" />
        </span>
      </div>

      <Card title="Historique des ordres" className="orders-table-card">
        {resource.loading && <Skeleton lines={8} />}
        {resource.error && <ErrorState message={resource.error} onRetry={loadOrders} />}
        {!resource.loading && !resource.error && orders.length === 0 && (
          <EmptyState
            title="Aucun ordre pour le moment"
            description={filter === 'TOUS'
              ? 'Passez un ordre depuis un actif pour le retrouver ici.'
              : 'Aucun ordre ne correspond à ce statut.'}
            action={<Link className="btn btn-primary" to="/markets">Explorer les marchés</Link>}
          />
        )}
        {!resource.loading && !resource.error && orders.length > 0 && (
          <DataTable key={filter} columns={columns} rows={orders} pageSize={20} />
        )}
      </Card>

      <ConfirmDialog
        open={Boolean(selectedOrder)}
        title="Annuler l’ordre"
        message={selectedOrder && (
          <>Confirmer l’annulation de l’ordre <span className="num">#{selectedOrder.id}</span> sur {selectedOrder.symbole} ?</>
        )}
        confirmLabel={canceling ? 'Annulation…' : 'Confirmer l’annulation'}
        confirmDisabled={canceling}
        destructive
        onConfirm={cancelSelectedOrder}
        onCancel={() => {
          if (!canceling) setSelectedOrder(null)
        }}
      />
    </div>
  )
}
