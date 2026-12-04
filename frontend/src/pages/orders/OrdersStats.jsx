import Card from '../../components/ui/Card'
import ErrorState from '../../components/ui/ErrorState'
import Skeleton from '../../components/ui/Skeleton'
import StatCard from '../../components/ui/StatCard'
import { formatMoney, formatNumber } from '../../utils/format'

export default function OrdersStats({ resource, onRetry }) {
  if (resource.loading) {
    return (
      <div className="orders-stats">
        {Array.from({ length: 4 }, (_, index) => (
          <Card className="stat-skeleton" key={index}><Skeleton lines={2} /></Card>
        ))}
      </div>
    )
  }
  if (resource.error) {
    return <div className="orders-stats"><ErrorState message={resource.error} onRetry={onRetry} /></div>
  }

  const orders = resource.data || []
  const allOrders = resource.summary || orders
  const executed = allOrders.filter((order) => order.statut === 'EXECUTE').length
  const pending = allOrders.filter((order) => order.statut === 'EN_ATTENTE').length
  const fees = allOrders.reduce((total, order) => total + (Number(order.frais) || 0), 0)

  return (
    <div className="orders-stats">
      <StatCard label="Ordres affichés" value={formatNumber(orders.length, 0)} />
      <StatCard label="Exécutés" value={formatNumber(executed, 0)} />
      <StatCard label="En attente" value={formatNumber(pending, 0)} />
      <StatCard label="Frais cumulés" value={formatMoney(fees, 'EUR')} />
    </div>
  )
}
