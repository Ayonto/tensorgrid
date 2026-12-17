import { useEffect, useState } from 'react'
import { initials } from './format'

const STATUS = {
  online: ['ok', 'Available'],
  unavailable: ['off', 'Unavailable'],
  busy: ['busy', 'Busy'],
  throttled: ['err', 'Throttled'],
  offline: ['off', 'Offline'],
  flagged: ['err', 'Flagged'],
  removed: ['off', 'Removed'],
  active: ['ok', 'Active'],
  requested: ['busy', 'Requested'],
  cancelled: ['off', 'Cancelled'],
  host_review: ['info', 'Host review'],
  suspended: ['err', 'Suspended'],
  deactivated: ['off', 'Deactivated'],
  pending: ['busy', 'Pending'],
  approved: ['ok', 'Approved'],
  rejected: ['err', 'Rejected'],
  draft: ['off', 'Draft'],
  queued: ['busy', 'Queued'],
  running: ['info', 'Running'],
  completed: ['off', 'Completed'],
  failed: ['err', 'Failed'],
  stopped: ['err', 'Stopped'],
  interrupted: ['busy', 'Interrupted'],
}

export function StatusBadge({ status }) {
  const [cls, label] = STATUS[status] || ['', status]
  return <span className={`badge ${cls}`}><span className="dot" />{label}</span>
}

export function NodeStatus({ node }) {
  return <StatusBadge status={node.status === 'online' && !node.rental_available ? 'unavailable' : node.status} />
}

export function Avatar({ user, size, className = 'a2' }) {
  const style = size ? { width: size, height: size, fontSize: size / 2.9 } : undefined
  return (
    <div className={`avatar ${className}`} style={style}>
      {user?.avatar_url ? <img src={user.avatar_url} alt="" referrerPolicy="no-referrer" /> : initials(user?.full_name)}
    </div>
  )
}

export function Loading({ label = 'Loading…' }) {
  return <div className="loading"><span className="spinner" />{label}</div>
}

export function Alert({ kind = 'err', children, onClose }) {
  if (!children) return null
  return (
    <div className={`alert ${kind}`} role={kind === 'err' ? 'alert' : 'status'}>
      <span>{children}</span>
      {onClose && <button className="close" onClick={onClose} aria-label="Dismiss">×</button>}
    </div>
  )
}

export function Empty({ title, children }) {
  return <div className="empty"><h3>{title}</h3>{children}</div>
}

export function Switch({ on, onChange, disabled, label }) {
  return (
    <button type="button" role="switch" aria-checked={on} aria-label={label} disabled={disabled}
      className={`switch${on ? ' on' : ''}`} onClick={() => onChange?.(!on)} />
  )
}

export function Confirm({ title, children, confirmLabel = 'Confirm', danger, busy, disabled, onConfirm, onCancel }) {
  useEffect(() => {
    const esc = (e) => e.key === 'Escape' && onCancel()
    window.addEventListener('keydown', esc)
    return () => window.removeEventListener('keydown', esc)
  }, [onCancel])
  return (
    <div className="modal-back" onMouseDown={(e) => e.target === e.currentTarget && onCancel()}>
      <div className="modal" role="dialog" aria-modal="true" aria-label={title}>
        <h3>{title}</h3>
        {children}
        <div className="actions">
          <button className="btn btn-ghost" onClick={onCancel} disabled={busy}>Cancel</button>
          <button className={`btn ${danger ? 'btn-danger' : 'btn-primary'}`} onClick={onConfirm} disabled={busy || disabled}>
            {busy ? 'Working…' : confirmLabel}
          </button>
        </div>
      </div>
    </div>
  )
}

export function CopyButton({ text, label = 'Copy' }) {
  const [done, setDone] = useState(false)
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text)
      setDone(true)
      setTimeout(() => setDone(false), 1500)
    } catch { /* clipboard blocked */ }
  }
  return <button type="button" className="btn btn-outline btn-sm" onClick={copy}>{done ? 'Copied' : label}</button>
}

export function AccessDenied({ title = 'Access denied', children }) {
  return (
    <div className="card" style={{ maxWidth: 560, margin: '40px auto', textAlign: 'center' }}>
      <h2 style={{ fontSize: 18, marginBottom: 8 }}>{title}</h2>
      <p className="muted" style={{ margin: 0 }}>{children}</p>
    </div>
  )
}
