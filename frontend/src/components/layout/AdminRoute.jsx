import { Navigate, Outlet } from 'react-router-dom'
import useAuth from '../../context/useAuth'

export default function AdminRoute() {
  const { user } = useAuth()
  return user?.role === 'ADMINISTRATEUR' ? <Outlet /> : <Navigate to="/" replace />
}
