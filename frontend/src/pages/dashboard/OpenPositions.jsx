import { Link } from 'react-router-dom'
import Card from '../../components/ui/Card'
import DataTable from '../../components/ui/DataTable'
import EmptyState from '../../components/ui/EmptyState'
import ErrorState from '../../components/ui/ErrorState'
import Pnl from '../../components/ui/Pnl'
import Skeleton from '../../components/ui/Skeleton'
import { formatMoney } from '../../utils/format'

export default function OpenPositions({ resource, onRetry }) {
  const positions = (resource.data?.positions || [])
    .filter((position) => position.ouverte)
    .sort((first, second) => second.valeur - first.valeur)
    .slice(0, 5)

  const columns = [
    {
      key: 'symbole',
      label: 'Symbole',
      render: (position) => (
        <Link to={`/markets/${encodeURIComponent(position.symbole)}`}>{position.symbole}</Link>
      ),
    },
    {
      key: 'valeur',
      label: 'Valeur',
      numeric: true,
      render: (position) => <span className="num">{formatMoney(position.valeur, 'EUR')}</span>,
    },
    {
      key: 'plus_value',
      label: 'P&L',
      numeric: true,
      render: (position) => <Pnl value={position.plus_value} currency="EUR" />,
    },
  ]

  return (
    <Card title="Positions ouvertes" actions={<Link className="btn btn-ghost" to="/portfolio">Voir tout</Link>}>
      {resource.loading && <Skeleton lines={5} />}
      {resource.error && <ErrorState message={resource.error} onRetry={onRetry} />}
      {!resource.loading && !resource.error && !positions.length && (
        <EmptyState title="Aucune position ouverte" description="Vos positions apparaîtront ici." />
      )}
      {!resource.loading && !resource.error && positions.length > 0 && (
        <DataTable columns={columns} rows={positions} rowKey="id" />
      )}
    </Card>
  )
}
