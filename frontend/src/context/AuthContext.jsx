import { useCallback, useEffect, useMemo, useState } from 'react'
import * as authApi from '../api/auth'
import AuthContext from './auth-context'

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [token, setToken] = useState(() => localStorage.getItem('pif_token'))
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    async function loadUser() {
      if (!localStorage.getItem('pif_token')) {
        setLoading(false)
        return
      }
      try {
        const currentUser = await authApi.me()
        if (active) setUser(currentUser)
      } catch {
        if (active) setUser(null)
      } finally {
        if (active) setLoading(false)
      }
    }
    loadUser()
    return () => {
      active = false
    }
  }, [])

  const login = useCallback(async (email, motDePasse) => {
    const result = await authApi.login(email, motDePasse)
    localStorage.setItem('pif_token', result.access_token)
    let currentUser
    try {
      currentUser = await authApi.me()
    } catch (error) {
      localStorage.removeItem('pif_token')
      throw error
    }
    setToken(result.access_token)
    setUser(currentUser)
    return currentUser
  }, [])

  const register = useCallback(async (nom, email, motDePasse) => {
    return authApi.register(nom, email, motDePasse)
  }, [])

  const logout = useCallback(() => {
    localStorage.removeItem('pif_token')
    setToken(null)
    setUser(null)
  }, [])

  const value = useMemo(() => ({ user, token, loading, login, register, logout }), [
    user,
    token,
    loading,
    login,
    register,
    logout,
  ])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
