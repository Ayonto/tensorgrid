import { Navigate, Route, Routes } from 'react-router-dom'
import { useAuth } from './core/auth'
import { RequireAuth, RequireCapability } from './core/guards'
import { navFor, ROUTES } from './core/registry'
import Shell from './core/Shell'
import SignIn from './core/SignIn'
import { AccessDenied } from './core/ui'

// "/" opens the first built page of the active mode (Marketplace for researchers, …).
function Home() {
  const { mode } = useAuth()
  const first = navFor(mode).find((t) => t.path)
  return first ? <Navigate to={first.path} replace /> : null
}

export default function App() {
  return (
    <Routes>
      <Route path="/signin" element={<SignIn />} />
      <Route element={<RequireAuth><Shell /></RequireAuth>}>
        <Route index element={<Home />} />
        {ROUTES.map((r) => (
          <Route key={r.path} path={r.path}
            element={<RequireCapability capability={r.capability} mode={r.mode}>{r.element}</RequireCapability>} />
        ))}
        <Route path="*" element={<AccessDenied title="Page not found">That page doesn't exist.</AccessDenied>} />
      </Route>
    </Routes>
  )
}
