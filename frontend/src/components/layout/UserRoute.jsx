import { Navigate, Outlet } from 'react-router-dom'
import useAuth from '../../context/useAuth'

// Les pages de trading et de formation sont réservées aux utilisateurs :
// un administrateur est renvoyé vers son espace dédié.
export default function UserRoute() {
  const { user } = useAuth()
  return user?.role === 'ADMINISTRATEUR' ? <Navigate to="/admin" replace /> : <Outlet />
}
