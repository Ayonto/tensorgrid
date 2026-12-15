import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api, tokenStore } from './api'

// Signed-in user + the active mode (Researcher / Host / Admin view of the same account).
const AuthContext = createContext(null)
const MODE_KEY = 'tg_mode'

export const MODES = [
  { id: 'researcher', label: 'Researcher', has: (u) => u.is_researcher },
  { id: 'host', label: 'Host', has: (u) => u.is_host },
  { id: 'admin', label: 'Admin', has: (u) => u.is_admin },
]

export function hasCapability(user, cap) {
  return !!user && !!MODES.find((m) => m.id === cap)?.has(user)
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(!!tokenStore.get())
  const [notice, setNotice] = useState(null)        // message shown on the sign-in page
  const [mode, setModeState] = useState(() => {
    try { return localStorage.getItem(MODE_KEY) || 'researcher' } catch { return 'researcher' }
  })

  const refresh = useCallback(async () => {
    if (!tokenStore.get()) { setUser(null); setLoading(false); return null }
    try {
      const me = await api('/auth/me')
      setUser(me)
      return me
    } catch (e) {
      if (e.status === 401 || e.status === 403) {
        tokenStore.clear()
        setUser(null)
        if (e.status === 403) setNotice(e.message)
      }
      return null
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { refresh() }, [refresh])

  // any 401 with a token (expired / revoked elsewhere) signs this tab out
  useEffect(() => {
    const ended = () => {
      tokenStore.clear()
      setUser(null)
      setNotice('Your session has ended. Please sign in again.')
    }
    window.addEventListener('tg:session-ended', ended)
    return () => window.removeEventListener('tg:session-ended', ended)
  }, [])

  const signIn = useCallback(({ token, user: u }) => {
    tokenStore.set(token)
    setNotice(null)
    setUser(u)
  }, [])

  const signOut = useCallback(async () => {
    try { await api('/auth/logout', { method: 'POST' }) } catch { /* already signed out */ }
    tokenStore.clear()
    setUser(null)
  }, [])

  const setMode = useCallback((m) => {
    setModeState(m)
    try { localStorage.setItem(MODE_KEY, m) } catch { /* private mode */ }
  }, [])

  // never sit in a mode the account doesn't have (e.g. host capability revoked)
  const activeMode = user && hasCapability(user, mode) ? mode : 'researcher'

  const value = useMemo(() => ({
    user, loading, notice, setNotice, mode: activeMode, setMode, refresh, signIn, signOut, setUser,
  }), [user, loading, notice, activeMode, setMode, refresh, signIn, signOut])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export const useAuth = () => useContext(AuthContext)
