import Badge from '../../components/ui/Badge'
import Card from '../../components/ui/Card'
import ErrorState from '../../components/ui/ErrorState'
import Pnl from '../../components/ui/Pnl'
import Skeleton from '../../components/ui/Skeleton'
import { formatNumber, formatPrice } from '../../utils/format'

export default function AssetPosition({ symbole, position, loading, error, onRetry }) {
  if (!loading && !error && !position) return null

  return (
    <Card title="Ma position">
      {loading && <Skeleton lines={5} />}
      {!loading && error && <ErrorState message={error} onRetry={onRetry} />}
      {!loading && !error && position && (
        <dl className="position-details">
          <div><dt>Statut</dt><dd><Badge variant="info">Ouverte</Badge></dd></div>
          <div><dt>Quantité</dt><dd className="num">{formatNumber(position.quantite, 4)}</dd></div>
          <div><dt>Prix moyen</dt><dd className="num">{formatPrice(symbole, position.prix_moyen)}</dd></div>
          <div><dt>Plus-value</dt><dd><Pnl value={position.plus_value} currency="EUR" /></dd></div>
          <div><dt>Stop-loss</dt><dd className="num">{formatPrice(symbole, position.stop_loss)}</dd></div>
          <div><dt>Take-profit</dt><dd className="num">{formatPrice(symbole, position.take_profit)}</dd></div>
        </dl>
      )}
    </Card>
  )
}
