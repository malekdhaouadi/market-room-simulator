import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import AdminRoute from './components/layout/AdminRoute'
import AppLayout from './components/layout/AppLayout'
import ProtectedRoute from './components/layout/ProtectedRoute'
import { AuthProvider } from './context/AuthContext'
import Dashboard from './pages/Dashboard'
import Login from './pages/Login'
import Register from './pages/Register'
import { ToastProvider } from './components/ui/Toast'
import './components/ui/ui.css'
import Markets from './pages/Markets'
import AssetDetail from './pages/AssetDetail'
import Portfolio from './pages/Portfolio'
import Orders from './pages/Orders'
import Risk from './pages/Risk'
import AI from './pages/AI'
import Stress from './pages/Stress'
import Insurance from './pages/Insurance'
import Admin from './pages/Admin'
import { MarketDataProvider } from './context/MarketDataProvider'

function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route element={<ProtectedRoute />}>
        <Route element={<AppLayout />}>
          <Route index element={<Dashboard />} />
          <Route path="markets" element={<Markets />} />
          <Route path="markets/:symbole" element={<AssetDetail />} />
          <Route path="orders" element={<Orders />} />
          <Route path="portfolio" element={<Portfolio />} />
          <Route path="risk" element={<Risk />} />
          <Route path="ai" element={<AI />} />
          <Route path="stress" element={<Stress />} />
          <Route path="assurance" element={<Insurance />} />
          <Route element={<AdminRoute />}>
            <Route path="admin" element={<Admin />} />
          </Route>
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <MarketDataProvider>
          <ToastProvider>
            <AppRoutes />
          </ToastProvider>
        </MarketDataProvider>
      </AuthProvider>
    </BrowserRouter>
  )
}
