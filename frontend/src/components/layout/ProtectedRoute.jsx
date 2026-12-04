import { Navigate, Outlet } from 'react-router-dom'
import useAuth from '../../context/useAuth'
import Skeleton from '../ui/Skeleton'

export default function ProtectedRoute() {
  const { token, loading } = useAuth()
  if (loading) {
    return <main className="route-loading"><Skeleton lines={3} /></main>
  }
  return token ? <Outlet /> : <Navigate to="/login" replace />
}
