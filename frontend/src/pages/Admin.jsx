import { useCallback, useEffect, useMemo, useState } from 'react'
import * as adminApi from '../api/admin'
import { extractError } from '../api/errors'
import Badge from '../components/ui/Badge'
import Card from '../components/ui/Card'
import ConfirmDialog from '../components/ui/ConfirmDialog'
import DataTable from '../components/ui/DataTable'
import EmptyState from '../components/ui/EmptyState'
import ErrorState from '../components/ui/ErrorState'
import Skeleton from '../components/ui/Skeleton'
import useAuth from '../context/useAuth'
import useToast from '../components/ui/useToast'
import { formatDateTime, formatMoney, formatNumber } from '../utils/format'
import './admin.css'

const initialResource = { data: null, loading: true, error: '' }

const activityVariants = {
  LOGIN_FAILED: 'loss',
  ORDER_REJECTED: 'loss',
  ORDER_AUTO_EXECUTED: 'info',
  POSITION_STOP_LOSS: 'info',
  POSITION_TAKE_PROFIT: 'info',
}

function ActivityBadge({ action }) {
  return <Badge variant={activityVariants[action] || 'neutre'}>{action}</Badge>
}

export default function Admin() {
  const { user: currentUser } = useAuth()
  const { showToast } = useToast()
  const [users, setUsers] = useState(initialResource)
  const [stats, setStats] = useState(initialResource)
  const [activity, setActivity] = useState(initialResource)
  const [selectedUser, setSelectedUser] = useState(null)
  const [deleting, setDeleting] = useState(false)

  const loadUsers = useCallback(async () => {
    setUsers((current) => ({ ...current, loading: true, error: '' }))
    try {
      setUsers({ data: await adminApi.users(), loading: false, error: '' })
    } catch (error) {
      setUsers((current) => ({ ...current, loading: false, error: extractError(error) }))
    }
  }, [])

  const loadStats = useCallback(async () => {
    setStats((current) => ({ ...current, loading: true, error: '' }))
    try {
      setStats({ data: await adminApi.stats(), loading: false, error: '' })
    } catch (error) {
      setStats((current) => ({ ...current, loading: false, error: extractError(error) }))
    }
  }, [])

  const loadActivity = useCallback(async () => {
    setActivity((current) => ({ ...current, loading: true, error: '' }))
    try {
      setActivity({ data: await adminApi.activity(50), loading: false, error: '' })
    } catch (error) {
      setActivity((current) => ({ ...current, loading: false, error: extractError(error) }))
    }
  }, [])

  const loadAll = useCallback(() => {
    void Promise.allSettled([loadUsers(), loadStats(), loadActivity()])
  }, [loadActivity, loadStats, loadUsers])

  useEffect(() => {
    loadAll()
  }, [loadAll])

  const updateRole = useCallback(async (target, role) => {
    try {
      await adminApi.setRole(target.id, role)
      showToast('Rôle mis à jour.', 'success')
      await loadUsers()
    } catch (error) {
      showToast(extractError(error), 'error')
    }
  }, [loadUsers, showToast])

  const updateStatus = useCallback(async (target) => {
    try {
      await adminApi.setStatus(target.id, !target.actif)
      showToast(target.actif ? 'Compte désactivé.' : 'Compte activé.', 'success')
      await loadUsers()
    } catch (error) {
      showToast(extractError(error), 'error')
    }
  }, [loadUsers, showToast])

  async function deleteSelectedUser() {
    if (!selectedUser || deleting) return
    setDeleting(true)
    try {
      await adminApi.deleteUser(selectedUser.id)
      setSelectedUser(null)
      showToast('Utilisateur supprimé.', 'success')
      await Promise.allSettled([loadUsers(), loadStats()])
    } catch (error) {
      showToast(extractError(error), 'error')
    } finally {
      setDeleting(false)
    }
  }

  const userColumns = useMemo(() => [
    { key: 'nom', label: 'Utilisateur', render: (target) => <div className="admin-identity"><strong>{target.nom}</strong><span>{target.email}</span></div> },
    {
      key: 'role',
      label: 'Rôle',
      render: (target) => (
        <select
          aria-label={`Rôle de ${target.nom}`}
          value={target.role}
          disabled={target.id === currentUser?.id}
          onChange={(event) => void updateRole(target, event.target.value)}
        >
          <option value="UTILISATEUR">Utilisateur</option>
          <option value="ADMINISTRATEUR">Administrateur</option>
        </select>
      ),
    },
    {
      key: 'actif',
      label: 'Compte',
      render: (target) => (
        <button
          className="admin-status-button"
          type="button"
          disabled={target.id === currentUser?.id}
          onClick={() => void updateStatus(target)}
        >
          <Badge variant={target.actif ? 'info' : 'neutre'}>{target.actif ? 'Actif' : 'Inactif'}</Badge>
        </button>
      ),
    },
    { key: 'niveau', label: 'Niveau' },
    { key: 'solde', label: 'Solde', numeric: true, render: (target) => target.solde === null ? '—' : formatMoney(target.solde) },
    { key: 'nombre_ordres', label: 'Ordres', numeric: true, render: (target) => formatNumber(target.nombre_ordres, 0) },
    { key: 'nombre_positions', label: 'Positions', numeric: true, render: (target) => formatNumber(target.nombre_positions, 0) },
    { key: 'date_creation', label: 'Inscription', render: (target) => <span className="num">{formatDateTime(target.date_creation)}</span> },
    {
      key: 'action',
      label: '',
      sortable: false,
      render: (target) => (
        <button
          className="btn btn-danger btn-small"
          type="button"
          disabled={target.id === currentUser?.id}
          onClick={() => setSelectedUser(target)}
        >
          Supprimer
        </button>
      ),
    },
  ], [currentUser?.id, updateRole, updateStatus])

  const activityColumns = useMemo(() => [
    { key: 'date', label: 'Date', render: (entry) => <span className="num">{formatDateTime(entry.date)}</span> },
    { key: 'action', label: 'Action', render: (entry) => <ActivityBadge action={entry.action} /> },
    { key: 'utilisateur_email', label: 'Compte', render: (entry) => entry.utilisateur_email || 'Anonyme' },
  ], [])

  const statCards = stats.data ? [
    ['Utilisateurs', stats.data.utilisateurs_total, `${formatNumber(stats.data.utilisateurs_actifs, 0)} actifs`],
    ['Ordres', stats.data.ordres_total, `${formatNumber(stats.data.ordres_en_attente, 0)} en attente`],
    ['Valeur des portefeuilles', formatMoney(stats.data.valeur_portefeuilles_total), `${formatNumber(stats.data.positions_ouvertes, 0)} positions ouvertes`],
    ['Prédictions IA', stats.data.predictions_total, `${formatNumber(stats.data.stress_runs_total, 0)} stress tests`],
  ] : []

  return (
    <div className="admin-page">
      {stats.loading && <div className="admin-stat-skeleton"><Skeleton lines={3} /></div>}
      {stats.error && <ErrorState message={stats.error} onRetry={loadStats} />}
      {stats.data && (
        <div className="admin-stats">
          {statCards.map(([label, value, description]) => (
            <section className="admin-stat" key={label}>
              <span>{label}</span>
              <strong className="num">{value}</strong>
              <small>{description}</small>
            </section>
          ))}
        </div>
      )}

      <Card title="Utilisateurs">
        {users.loading && <Skeleton lines={8} />}
        {users.error && <ErrorState message={users.error} onRetry={loadUsers} />}
        {users.data && !users.loading && users.data.length === 0 && (
          <EmptyState title="Aucun utilisateur" description="Aucun compte utilisateur n’est présent." />
        )}
        {users.data?.length > 0 && !users.loading && (
          <DataTable columns={userColumns} rows={users.data} />
        )}
      </Card>

      <Card title="Journal d’audit">
        {activity.loading && <Skeleton lines={6} />}
        {activity.error && <ErrorState message={activity.error} onRetry={loadActivity} />}
        {activity.data && !activity.loading && activity.data.length === 0 && (
          <EmptyState title="Aucune activité récente" description="Le journal d’audit ne contient pas encore d’événement." />
        )}
        {activity.data?.length > 0 && !activity.loading && (
          <DataTable columns={activityColumns} rows={activity.data} pageSize={20} />
        )}
      </Card>

      <ConfirmDialog
        open={Boolean(selectedUser)}
        title="Supprimer l’utilisateur"
        message={selectedUser && (
          <>
            Supprimer le compte de <strong>{selectedUser.nom}</strong> et ses données de trading, de stress tests et d’assurance ?
            Les événements historiques du journal d’audit seront conservés sans rattachement à ce compte.
          </>
        )}
        confirmLabel={deleting ? 'Suppression…' : 'Supprimer définitivement'}
        confirmDisabled={deleting}
        destructive
        onConfirm={() => void deleteSelectedUser()}
        onCancel={() => {
          if (!deleting) setSelectedUser(null)
        }}
      />
    </div>
  )
}
