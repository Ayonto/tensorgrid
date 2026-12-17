import { useEffect, useRef, useState } from 'react'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { MODES, useAuth } from './auth'
import { hasRoute, navFor } from './registry'
import { Avatar } from './ui'
import { EscrowProvider } from '../features/wallet/Escrow'
import RentalUpdates from '../features/rentals/RentalUpdates'
import brandMark from '../../assets/tensorgrid-mark-white.svg'

function ModeSwitch() {
  const { user, mode, setMode } = useAuth()
  const navigate = useNavigate()
  const modes = MODES.filter((m) => m.has(user))
  if (modes.length < 2) return null
  const go = (m) => {
    setMode(m)
    navigate('/')
  }
  return (
    <div className="segmented" role="tablist" aria-label="Active mode">
      {modes.map((m) => (
        <button key={m.id} role="tab" aria-selected={mode === m.id} className={mode === m.id ? 'on' : ''}
          onClick={() => go(m.id)}>{m.label}</button>
      ))}
    </div>
  )
}

function UserMenu() {
  const { user, signOut } = useAuth()
  const [open, setOpen] = useState(false)
  const ref = useRef(null)
  const navigate = useNavigate()
  useEffect(() => {
    const close = (e) => ref.current && !ref.current.contains(e.target) && setOpen(false)
    document.addEventListener('mousedown', close)
    return () => document.removeEventListener('mousedown', close)
  }, [])
  const out = async () => {
    await signOut()
    navigate('/signin')
  }
  return (
    <div className="menu-wrap" ref={ref}>
      <button className="menu-btn" onClick={() => setOpen((o) => !o)} aria-label="Account menu" aria-expanded={open}>
        <Avatar user={user} />
      </button>
      {open && (
        <div className="menu" onClick={() => setOpen(false)}>
          <div className="who"><b>{user.full_name}</b><span>{user.email}</span></div>
          {hasRoute('/account') && <Link to="/account">Account</Link>}
          <button onClick={out}>Sign out</button>
        </div>
      )}
    </div>
  )
}

export default function Shell() {
  const { user, mode } = useAuth()
  const links = navFor(mode)
  const { pathname } = useLocation()
  const nav = useRef(null)
  useEffect(() => {
    const bar = nav.current
    const showActiveTab = () => {
      if (bar.scrollWidth > bar.clientWidth) {
        bar.querySelector('[aria-current="page"]')?.scrollIntoView({ block: 'nearest', inline: 'nearest' })
      }
    }
    showActiveTab()
    window.addEventListener('resize', showActiveTab)
    return () => window.removeEventListener('resize', showActiveTab)
  }, [mode, pathname])
  return (
    <>
      <header className="appbar">
        <Link to="/" className="brand">
          <span className="logo"><img src={brandMark} width="18" alt="" /></span>TensorGrid
        </Link>
        <nav className="nav" ref={nav}>
          {links.map((t) => (t.path ? (
            <NavLink key={t.label} to={t.path} className={({ isActive }) => (isActive ? 'active' : '')}>
              {t.label}
            </NavLink>
          ) : (
            <a key={t.label}>{t.label}</a>
          )))}
        </nav>
        <div className="right">
          {user.status === 'host_review' && <span className="badge info">Host request under review</span>}
          <ModeSwitch />
          {(user.is_researcher || user.is_host) && <RentalUpdates key={user.id} />}
          <UserMenu />
        </div>
      </header>
      <main className="app-main"><EscrowProvider key={user.id}><Outlet /></EscrowProvider></main>
    </>
  )
}
