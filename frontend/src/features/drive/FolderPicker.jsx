import { useEffect, useState } from 'react'
import { api } from '../../core/api'
import { Alert, Loading } from '../../core/ui'
import { useFetch } from '../../core/useFetch'

/** Browse My Drive and pick a folder to use as a workspace. */
export default function FolderPicker({ onCancel, onCreated }) {
  const [parent, setParent] = useState('root')
  const { data, error, loading } = useFetch(`/drive/folders?parent=${encodeURIComponent(parent)}`)
  const [name, setName] = useState('')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState(null)
  const path = data?.path || []
  const here = path[path.length - 1]
  const atRoot = parent === 'root' || path.length <= 1

  useEffect(() => { setName(atRoot ? '' : here?.name || '') }, [here?.id, atRoot]) // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    const esc = (e) => e.key === 'Escape' && !busy && onCancel()
    window.addEventListener('keydown', esc)
    return () => window.removeEventListener('keydown', esc)
  }, [busy, onCancel])

  const create = async () => {
    setBusy(true)
    setErr(null)
    try {
      onCreated(await api('/workspaces', { method: 'POST', body: { folder_id: here.id, name: name.trim() || null } }))
    } catch (e) {
      setErr(e.message)
      setBusy(false)
    }
  }

  return (
    <div className="modal-back" onMouseDown={(e) => e.target === e.currentTarget && !busy && onCancel()}>
      <div className="modal modal-lg" role="dialog" aria-modal="true" aria-label="Add workspace">
        <h3>Add workspace</h3>
        <p>Pick the Drive folder that holds your training code. Everything inside it is copied to the node when a job runs.</p>
        <div className="crumbs">
          {path.map((p, i) => (
            <span key={p.id}>
              {i > 0 && <span className="faint"> / </span>}
              {i < path.length - 1
                ? <button type="button" className="btn-link" onClick={() => setParent(i === 0 ? 'root' : p.id)}>{p.name}</button>
                : <b>{p.name}</b>}
            </span>
          ))}
        </div>
        <div className="folder-list">
          {loading && !data && <Loading label="Opening Drive…" />}
          {data && data.folders.length === 0 && <div className="muted" style={{ padding: 16, fontSize: 13 }}>No folders inside.</div>}
          {data?.folders.map((f) => (
            <button key={f.id} type="button" className="folder-row" onClick={() => setParent(f.id)}>
              <span className="folder-ico" aria-hidden="true" />{f.name}<span className="faint" style={{ marginLeft: 'auto' }}>›</span>
            </button>
          ))}
        </div>
        <Alert>{error || err}</Alert>
        <div className="field" style={{ marginTop: 14, marginBottom: 0 }}>
          <label htmlFor="ws-name">Workspace name</label>
          <input id="ws-name" className="input" maxLength={120} disabled={atRoot} value={name}
            placeholder={atRoot ? 'Open a folder first' : here?.name} onChange={(e) => setName(e.target.value)} />
        </div>
        <div className="actions">
          <button className="btn btn-ghost" onClick={onCancel} disabled={busy}>Cancel</button>
          <button className="btn btn-primary" onClick={create} disabled={busy || atRoot || !here}>
            {busy ? 'Adding…' : 'Use this folder'}
          </button>
        </div>
      </div>
    </div>
  )
}
