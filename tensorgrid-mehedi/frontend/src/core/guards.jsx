import { useEffect } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { hasCapability, useAuth } from './auth'
import { AccessDenied, Loading } from './ui'

const DENIED = {
  host: 'This page needs the Host capability. Researchers can apply under Account → Capabilities; an administrator approves each request.',
  admin: 'This page is for administrators only.',
  researcher: 'You do not have access to this page.',
}

export function RequireAuth({ children }) {
  const { user, loading } = useAuth()
  const location = useLocation()
  if (loading) return <Loading label="Signing you in…" />
  if (!user) return <Navigate to="/signin" replace state={{ from: location.pathname }} />
  return children
}

/** Checks the capability, and switches the top bar to the page's mode if needed. */
export function RequireCapability({ capability, mode, children }) {
  const { user, mode: current, setMode } = useAuth()
  const allowed = hasCapability(user, capability)
  useEffect(() => {
    if (allowed && mode !== current && hasCapability(user, mode)) setMode(mode)
  }, [allowed, mode, current, user, setMode])
  if (!allowed) return <AccessDenied>{DENIED[capability]}</AccessDenied>
  return children
}
