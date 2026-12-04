import { Link } from 'react-router-dom'
import Badge from '../../components/ui/Badge'
import Card from '../../components/ui/Card'
import DataTable from '../../components/ui/DataTable'
import EmptyState from '../../components/ui/EmptyState'
import ErrorState from '../../components/ui/ErrorState'
import Skeleton from '../../components/ui/Skeleton'
import { formatDateTime, formatNumber, formatPrice } from '../../utils/format'

const orderStatuses = {
  EN_ATTENTE: { label: 'En attente', variant: 'warn' },
  EXECUTE: { label: 'Exécuté', variant: 'info' },
  REJETE: { label: 'Rejeté', variant: 'neutre' },
  ANNULE: { label: 'Annulé', variant: 'neutre' },
}

export default function RecentOrders({ resource, onRetry }) {
  const recentOrders = [...(resource.data || [])]
    .sort((first, second) => new Date(second.date_creation) - new Date(first.date_creation))
    .slice(0, 5)

  const columns = [
    {
      key: 'date_creation',
      label: 'Date',
      render: (order) => <span className="num">{formatDateTime(order.date_creation)}</span>,
    },
    { key: 'symbole', label: 'Symbole' },
    {
      key: 'sens',
      label: 'Sens',
      render: (order) => <Badge variant={order.sens === 'ACHAT' ? 'info' : 'neutre'}>{order.sens}</Badge>,
    },
    {
      key: 'quantite',
      label: 'Quantité',
      numeric: true,
      render: (order) => <span className="num">{formatNumber(order.quantite, 4)}</span>,
    },
    {
      key: 'prix_execution',
      label: 'Prix',
      numeric: true,
      render: (order) => (
        <span className="num">
          {formatPrice(order.symbole, order.prix_execution ?? order.prix_limite)}
        </span>
      ),
    },
    {
      key: 'statut',
      label: 'Statut',
      render: (order) => {
        const status = orderStatuses[order.statut] || { label: order.statut, variant: 'neutre' }
        return <Badge variant={status.variant}>{status.label}</Badge>
      },
    },
  ]

  return (
    <Card title="Dernières transactions" actions={<Link className="btn btn-ghost" to="/orders">Voir tout</Link>}>
      {resource.loading && <Skeleton lines={5} />}
      {resource.error && <ErrorState message={resource.error} onRetry={onRetry} />}
      {!resource.loading && !resource.error && recentOrders.length === 0 && (
        <EmptyState title="Aucun ordre récent" description="Vos ordres apparaîtront ici." />
      )}
      {!resource.loading && !resource.error && recentOrders.length > 0 && (
        <DataTable columns={columns} rows={recentOrders} />
      )}
    </Card>
  )
}
