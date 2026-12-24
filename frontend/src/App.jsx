import { lazy, Suspense } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import AdminRoute from './components/layout/AdminRoute'
import AdminLayout from './components/layout/AdminLayout'
import AppLayout from './components/layout/AppLayout'
import OnboardingGuard from './components/layout/OnboardingGuard'
import ProtectedRoute from './components/layout/ProtectedRoute'
import UserRoute from './components/layout/UserRoute'
import { AuthProvider } from './context/AuthContext'
import { GamificationProvider } from './context/GamificationContext'
import { ToastProvider } from './components/ui/Toast'
import './components/ui/ui.css'
import { MarketDataProvider } from './context/MarketDataProvider'
import { RewardProvider } from './animations/rewards/RewardProvider'

// Eagerly loaded (always needed immediately after auth)
import Dashboard from './pages/Dashboard'
import Login from './pages/Login'
import Register from './pages/Register'
import Markets from './pages/Markets'
import AssetDetail from './pages/AssetDetail'
import Portfolio from './pages/Portfolio'
import Orders from './pages/Orders'
import Risk from './pages/Risk'
import AI from './pages/AI'
import Stress from './pages/Stress'
import Insurance from './pages/Insurance'
import Admin from './pages/Admin'

// Lazy-loaded heavy pages
const Onboarding = lazy(() => import('./pages/Onboarding'))
const Learn      = lazy(() => import('./pages/Learn'))
const LessonPlayer = lazy(() => import('./pages/lesson/LessonPlayer'))
const Classement = lazy(() => import('./pages/Classement'))

const AnimationsDevPage = import.meta.env.DEV
  ? lazy(() => import('./pages/dev/AnimationsDevPage'))
  : null

function PageFallback() {
  return (
    <div style={{ display: 'grid', gap: 14, padding: 16 }}>
      <div className="card" style={{ padding: 20 }}>
        <div className="skeleton-stack">
          <span className="skeleton-line" />
          <span className="skeleton-line" />
          <span className="skeleton-line" style={{ width: '70%' }} />
        </div>
      </div>
    </div>
  )
}

function LessonFallback() {
  return (
    <div style={{ minHeight: '100dvh', display: 'grid', placeItems: 'center', background: 'var(--bg)' }}>
      <PageFallback />
    </div>
  )
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route element={<ProtectedRoute />}>
        {/* Espace administrateur : menu latéral dédié */}
        <Route element={<AdminRoute />}>
          <Route path="admin" element={<AdminLayout />}>
            <Route index element={<Admin section="dashboard" />} />
            <Route path="utilisateurs" element={<Admin section="users" />} />
            <Route path="journal" element={<Admin section="journal" />} />
            <Route path="donnees" element={<Admin section="data" />} />
          </Route>
        </Route>
        {/* Espace utilisateur : barre de navigation en haut */}
        <Route element={<UserRoute />}>
        {/* Onboarding – protected but no sidebar, lazily loaded */}
        <Route
          path="/onboarding"
          element={
            <Suspense fallback={<PageFallback />}>
              <Onboarding />
            </Suspense>
          }
        />
        {/* All app pages – guarded: redirect to /onboarding if quiz not done */}
        <Route element={<OnboardingGuard />}>
          <Route
            path="learn/lesson/:id"
            element={
              <Suspense fallback={<LessonFallback />}>
                <LessonPlayer />
              </Suspense>
            }
          />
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
            <Route
              path="learn"
              element={
                <Suspense fallback={<PageFallback />}>
                  <Learn />
                </Suspense>
              }
            />
            <Route
              path="classement"
              element={
                <Suspense fallback={<PageFallback />}>
                  <Classement />
                </Suspense>
              }
            />
            {AnimationsDevPage && (
              <Route
                path="dev/animations"
                element={
                  <Suspense fallback={null}>
                    <AnimationsDevPage />
                  </Suspense>
                }
              />
            )}
          </Route>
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
            <RewardProvider>
              <GamificationProvider>
                <AppRoutes />
              </GamificationProvider>
            </RewardProvider>
          </ToastProvider>
        </MarketDataProvider>
      </AuthProvider>
    </BrowserRouter>
  )
}
