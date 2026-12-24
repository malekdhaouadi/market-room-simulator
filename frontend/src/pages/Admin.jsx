import { useCallback, useEffect, useMemo, useState } from 'react'
import * as adminApi from '../api/admin'
import * as marketApi from '../api/market'
import * as stressApi from '../api/stress'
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

export default function Admin({ section = 'dashboard' }) {
  const { user: currentUser } = useAuth()
  const { showToast } = useToast()
  const [users, setUsers] = useState(initialResource)
  const [stats, setStats] = useState(initialResource)
  const [activity, setActivity] = useState(initialResource)
  const [platform, setPlatform] = useState(initialResource)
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

  // Données de référence : actifs suivis, banques et scénarios de stress
  const loadPlatform = useCallback(async () => {
    setPlatform((current) => ({ ...current, loading: true, error: '' }))
    try {
      const [assets, banks, scenarios] = await Promise.all([
        marketApi.assets(), stressApi.banks(), stressApi.scenarios(),
      ])
      setPlatform({ data: { assets, banks, scenarios }, loading: false, error: '' })
    } catch (error) {
      setPlatform((current) => ({ ...current, loading: false, error: extractError(error) }))
    }
  }, [])

  // Chaque rubrique ne charge que ce qu'elle affiche
  useEffect(() => {
    const loaders = {
      dashboard: [loadStats, loadActivity],
      users: [loadUsers],
      journal: [loadActivity],
      data: [loadStats, loadPlatform],
    }[section] ?? []
    void Promise.allSettled(loaders.map((load) => load()))
  }, [section, loadActivity, loadPlatform, loadStats, loadUsers])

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
      await loadUsers()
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
    { key: 'details', label: 'Détails', sortable: false, render: (entry) => entry.details || '—' },
  ], [])

  const statCards = stats.data ? [
    ['Utilisateurs', stats.data.utilisateurs_total, `${formatNumber(stats.data.utilisateurs_actifs, 0)} actifs · ${formatNumber(stats.data.administrateurs, 0)} admin`],
    ['Ordres', stats.data.ordres_total, `${formatNumber(stats.data.ordres_executes, 0)} exécutés · ${formatNumber(stats.data.ordres_en_attente, 0)} en attente`],
    ['Valeur des portefeuilles', formatMoney(stats.data.valeur_portefeuilles_total), `${formatNumber(stats.data.positions_ouvertes, 0)} positions ouvertes`],
    ['Volume échangé', formatMoney(stats.data.volume_echange_total), `${formatNumber(stats.data.transactions_total, 0)} transactions`],
    ['Prédictions IA', stats.data.predictions_total, 'générées par les utilisateurs'],
    ['Stress tests', stats.data.stress_runs_total, 'simulations lancées'],
    ['Contrats d’assurance', stats.data.contrats_assurance_total, `${formatNumber(stats.data.assures_total, 0)} assurés`],
    ['Ratio de sinistralité', formatNumber(stats.data.ratio_sinistralite_global, 3), 'sinistres payés / primes'],
  ] : []

  const assetColumns = [
    { key: 'symbole', label: 'Symbole', render: (a) => <span className="num">{a.symbole}</span> },
    { key: 'nom', label: 'Nom' },
    { key: 'type', label: 'Type' },
  ]

  const bankColumns = [
    { key: 'nom', label: 'Banque' },
    { key: 'type', label: 'Type' },
    { key: 'ratio_solvabilite', label: 'Solvabilité', numeric: true, render: (b) => formatNumber(b.ratio_solvabilite, 4) },
    { key: 'taux_npl', label: 'Créances douteuses', numeric: true, render: (b) => formatNumber(b.taux_npl, 4) },
    { key: 'ratio_liquidite', label: 'Liquidité', numeric: true, render: (b) => formatNumber(b.ratio_liquidite, 2) },
  ]

  const scenarioColumns = [
    { key: 'nom', label: 'Scénario' },
    { key: 'description', label: 'Description', render: (sc) => sc.description || '—' },
  ]

  const statsBlock = (
    <>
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
    </>
  )

  const activityBlock = (title, pageSize) => (
    <Card title={title}>
      {activity.loading && <Skeleton lines={6} />}
      {activity.error && <ErrorState message={activity.error} onRetry={loadActivity} />}
      {activity.data && !activity.loading && activity.data.length === 0 && (
        <EmptyState title="Aucune activité récente" description="Le journal d’audit ne contient pas encore d’événement." />
      )}
      {activity.data?.length > 0 && !activity.loading && (
        <DataTable columns={activityColumns} rows={activity.data} pageSize={pageSize} />
      )}
    </Card>
  )

  return (
    <div className="admin-page">
      {section === 'dashboard' && (
        <>
          {statsBlock}
          {activityBlock('Dernières activités', 8)}
        </>
      )}

      {section === 'users' && (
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
      )}

      {section === 'journal' && activityBlock('Journal d’audit', 20)}

      {section === 'data' && (
        <>
          {platform.loading && <Skeleton lines={8} />}
          {platform.error && <ErrorState message={platform.error} onRetry={loadPlatform} />}
          {platform.data && (
            <>
              <Card title={`Actifs suivis (${platform.data.assets.length})`}>
                <DataTable columns={assetColumns} rows={platform.data.assets} pageSize={10} />
              </Card>
              <Card title={`Banques du stress test (${platform.data.banks.length})`}>
                <DataTable columns={bankColumns} rows={platform.data.banks} pageSize={10} />
              </Card>
              <Card title={`Scénarios de stress (${platform.data.scenarios.length})`}>
                <DataTable columns={scenarioColumns} rows={platform.data.scenarios} pageSize={10} />
              </Card>
            </>
          )}
          {stats.data && (
            <Card title="Assurance">
              <div className="admin-stats">
                {[
                  ['Primes collectées', formatMoney(stats.data.primes_collectees_total)],
                  ['Sinistres déclarés', formatMoney(stats.data.sinistres_declares_total)],
                  ['Sinistres payés', formatMoney(stats.data.sinistres_payes_total)],
                  ['Ratio de sinistralité', formatNumber(stats.data.ratio_sinistralite_global, 3)],
                ].map(([label, value]) => (
                  <section className="admin-stat" key={label}>
                    <span>{label}</span>
                    <strong className="num">{value}</strong>
                  </section>
                ))}
              </div>
            </Card>
          )}
        </>
      )}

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
