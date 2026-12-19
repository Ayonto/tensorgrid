import { useState } from 'react'
import { Link, useLocation, useSearchParams } from 'react-router-dom'
import { api } from '../../core/api'
import { dateTime, timeAgo } from '../../core/format'
import { Alert, Confirm, Empty, Loading, StatusBadge } from '../../core/ui'
import { useFetch } from '../../core/useFetch'
import { downloadResult, fileSize, startDriveConnect } from './driveApi'
import FolderPicker from './FolderPicker'

const ext = (path) => (path.includes('.') ? `.${path.split('.').pop().toLowerCase()}` : '')

function ConnectDrive({ status, onError }) {
  const [busy, setBusy] = useState(false)
  const connect = async () => {
    setBusy(true)
    try {
      await startDriveConnect()
    } catch (e) {
      onError(e.message)
      setBusy(false)
    }
  }
  return (
    <div className="card drive-connect">
      <div className="drive-logo" aria-hidden="true" />
      <h2>{status?.expired ? 'Reconnect Google Drive' : 'Connect Google Drive'}</h2>
      <p className="muted">
        Choose a Drive folder as a workspace. Its files are copied into the node's isolated folder when a job runs, and
        the checkpoints and outputs your jobs save are put back in your Drive under <b>TensorGrid results</b>.
      </p>
      <button className="btn btn-primary btn-lg" onClick={connect} disabled={busy || !status?.available}>
        {busy ? 'Opening Google…' : status?.expired ? 'Reconnect Google Drive' : 'Connect Google Drive'}
      </button>
      {status && !status.available && <p className="help">Google Drive is not available right now.</p>}
    </div>
  )
}

function RunFiles({ ws }) {
  const item = (label, mark, missing, types) => (
    <div className="run-file">
      <div className="spec"><span className="k">{label}</span>
        <span className="v mono" style={{ fontSize: 13 }}>{mark ? mark.path : <span className="faint">Not marked</span>}</span></div>
      {missing && <span className="badge err">No longer in the folder</span>}
      {!mark && <span className="help" style={{ margin: 0 }}>{types.join(' ')}</span>}
    </div>
  )
  return (
    <div className="grid cols-2" style={{ marginBottom: 16 }}>
      {item('Training script', ws.script, ws.script_missing, ws.script_types)}
      {item('Config file', ws.config, ws.config_missing, ws.config_types)}
    </div>
  )
}

function Files({ ws, onMark, busy }) {
  const isScript = (f) => ws.script_types.includes(ext(f.path))
  const isConfig = (f) => ws.config_types.includes(ext(f.path))
  return (
    <div className="panel" style={{ marginBottom: 16 }}>
      <div className="panel-head"><h3>Files</h3>
        <span className="faint" style={{ fontSize: 12 }}>{ws.files.length} file{ws.files.length === 1 ? '' : 's'}{ws.truncated ? ' (first 1000 shown)' : ''}</span>
      </div>
      {ws.files.length === 0 ? (
        <Empty title="This folder is empty">Add your training script and config to the folder in Google Drive, then refresh.</Empty>
      ) : (
        <div className="table-wrap" style={{ maxHeight: 420, overflowY: 'auto' }}>
          <table className="table stack-table">
            <thead><tr><th>Path</th><th>Size</th><th>Modified</th><th style={{ textAlign: 'right' }}>Use as</th></tr></thead>
            <tbody>
              {ws.files.map((f) => {
                const script = ws.script?.file_id === f.id
                const config = ws.config?.file_id === f.id
                return (
                  <tr key={f.id}>
                    <td className="row-title">
                      <span className="path">{f.path}</span>
                      {script && <span className="badge accent" style={{ marginLeft: 8 }}>Training script</span>}
                      {config && <span className="badge info" style={{ marginLeft: 8 }}>Config</span>}
                      {!f.copyable && <span className="badge" style={{ marginLeft: 8 }} title="Google Docs, Sheets and Slides are not copied to the node">Not copied</span>}
                    </td>
                    <td className="num muted" data-label="Size">{fileSize(f.size)}</td>
                    <td className="muted" data-label="Modified">{timeAgo(f.modified_at)}</td>
                    <td className="row-actions" data-label="Use as">
                      {isScript(f) && (
                        <button className="btn btn-ghost btn-sm" disabled={busy}
                          onClick={() => onMark({ script_file_id: script ? null : f.id })}>{script ? 'Unmark' : 'Script'}</button>
                      )}
                      {isConfig(f) && (
                        <button className="btn btn-ghost btn-sm" disabled={busy}
                          onClick={() => onMark({ config_file_id: config ? null : f.id })}>{config ? 'Unmark' : 'Config'}</button>
                      )}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

function Results({ workspaceId, onError }) {
  const { data, loading } = useFetch(`/workspaces/${workspaceId}/results`)
  const [busyId, setBusyId] = useState(null)
  const download = async (f) => {
    setBusyId(f.id)
    try {
      await downloadResult(f.id, f.path.split('/').pop())
    } catch (e) {
      onError(e.message)
    } finally {
      setBusyId(null)
    }
  }
  return (
    <div className="panel">
      <div className="panel-head"><h3>Checkpoints &amp; outputs</h3>
        <span className="faint" style={{ fontSize: 12 }}>saved to Drive / TensorGrid results</span></div>
      {loading && !data && <Loading />}
      {data && data.length === 0 && (
        <Empty title="No results yet">Files your jobs write to their output and checkpoint folders appear here.</Empty>
      )}
      {data?.map(({ job, files }) => (
        <div key={job.id} className="result-job">
          <div className="between" style={{ marginBottom: files.length ? 8 : 0 }}>
            <span><b>{job.name}</b> <span className="faint">#{job.id}</span></span>
            <span className="row gap-sm" style={{ alignItems: 'center' }}>
              <span className="faint" style={{ fontSize: 12 }}>{job.finished_at ? dateTime(job.finished_at) : job.started_at ? `started ${timeAgo(job.started_at)}` : ''}</span>
              <StatusBadge status={job.status} />
            </span>
          </div>
          {files.length === 0 && <div className="help" style={{ margin: 0 }}>No files saved.</div>}
          {files.map((f) => (
            <div key={f.id} className="result-file">
              <span className={`badge ${f.kind === 'checkpoint' ? 'accent' : ''}`}>{f.kind}</span>
              <span className="path">{f.path}</span>
              <span className="num muted" style={{ marginLeft: 'auto' }}>{fileSize(f.size_bytes)}</span>
              {f.drive_link && <a className="btn btn-ghost btn-sm" href={f.drive_link} target="_blank" rel="noreferrer">Open in Drive</a>}
              <button className="btn btn-outline btn-sm" onClick={() => download(f)} disabled={busyId === f.id}>
                {busyId === f.id ? 'Downloading…' : 'Download'}
              </button>
            </div>
          ))}
        </div>
      ))}
    </div>
  )
}

function WorkspaceDetail({ id, onRemoved, onError }) {
  const { data: ws, error, loading, reload, setData } = useFetch(`/workspaces/${id}`)
  const [busy, setBusy] = useState(false)
  const [removing, setRemoving] = useState(false)

  const mark = async (change) => {
    setBusy(true)
    try {
      const out = await api(`/workspaces/${id}/marks`, { method: 'PUT', body: change })
      setData((d) => ({ ...d, ...out, script_missing: false, config_missing: false }))
    } catch (e) {
      onError(e.message)
    } finally {
      setBusy(false)
    }
  }
  const remove = async () => {
    setBusy(true)
    try {
      await api(`/workspaces/${id}`, { method: 'DELETE' })
      onRemoved()
    } catch (e) {
      onError(e.message)
      setBusy(false)
      setRemoving(false)
    }
  }

  if (loading && !ws) return <div className="card"><Loading label="Reading the folder from Google Drive…" /></div>
  if (!ws) return <Alert>{error}</Alert>
  return (
    <>
      <div className="card" style={{ marginBottom: 16 }}>
        <div className="between wrap">
          <div>
            <h2 style={{ fontSize: 17 }}>{ws.name}</h2>
            <div className="path muted" style={{ marginTop: 4 }}>{ws.drive_folder_path}</div>
          </div>
          <div className="row gap-sm">
            <Link className="btn btn-primary btn-sm" to={`/jobs/new?workspace_id=${ws.id}`}>New job</Link>
            <a className="btn btn-outline btn-sm" href={ws.drive_link} target="_blank" rel="noreferrer">Open in Drive</a>
            <button className="btn btn-ghost btn-sm" onClick={reload} disabled={loading}>{loading ? 'Refreshing…' : 'Refresh'}</button>
            <button className="btn btn-ghost btn-sm" onClick={() => setRemoving(true)}>Remove</button>
          </div>
        </div>
        <div className="divider" />
        <RunFiles ws={ws} />
        <div className="empty-note">Mark the script your jobs start and the config file they read. The config path is given to the job as TG_CONFIG_FILE.</div>
      </div>
      <Alert>{error}</Alert>
      <Files ws={ws} onMark={mark} busy={busy} />
      <Results workspaceId={id} onError={onError} />
      {removing && (
        <Confirm title={`Remove ${ws.name}?`} confirmLabel="Remove workspace" danger busy={busy}
          onConfirm={remove} onCancel={() => setRemoving(false)}>
          <p>TensorGrid stops using this folder. Nothing is deleted from your Google Drive.</p>
        </Confirm>
      )}
    </>
  )
}

export default function Workspaces() {
  const location = useLocation()
  const [params, setParams] = useSearchParams()
  const status = useFetch('/drive/status')
  const list = useFetch('/workspaces')
  const [picking, setPicking] = useState(false)
  const [disconnecting, setDisconnecting] = useState(false)
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState(location.state?.message || null)
  const [err, setErr] = useState(location.state?.error || null)
  const s = status.data
  const workspaces = list.data || []
  const selected = workspaces.find((w) => w.id === Number(params.get('ws'))) || workspaces[0]
  const select = (id) => setParams(id ? { ws: String(id) } : {}, { replace: true })

  const disconnect = async () => {
    setBusy(true)
    try {
      await api('/drive/connection', { method: 'DELETE' })
      setMsg('Google Drive disconnected.')
      status.reload()
    } catch (e) {
      setErr(e.message)
    } finally {
      setBusy(false)
      setDisconnecting(false)
    }
  }

  return (
    <>
      <div className="page-head">
        <div><h1>Workspaces</h1><p>Google Drive folders your training jobs run from</p></div>
        {s?.connected && (
          <div className="actions"><button className="btn btn-primary" onClick={() => setPicking(true)}>+ Add workspace</button></div>
        )}
      </div>
      <Alert kind="ok" onClose={() => setMsg(null)}>{msg}</Alert>
      <Alert onClose={() => setErr(null)}>{err || status.error || list.error}</Alert>
      {status.loading && !s && <Loading />}

      {s && !s.connected && <ConnectDrive status={s} onError={setErr} />}

      {s?.connected && (
        <>
          <div className="drive-bar">
            <span className="drive-logo sm" aria-hidden="true" />
            <span>Google Drive connected{s.google_email && <> as <b>{s.google_email}</b></>}</span>
            <button className="btn btn-ghost btn-sm" style={{ marginLeft: 'auto' }} onClick={() => setDisconnecting(true)}>Disconnect</button>
          </div>
          {list.data && workspaces.length === 0 && (
            <div className="card">
              <Empty title="No workspaces yet">
                Pick the Drive folder that holds your training code.
                <div style={{ marginTop: 14 }}><button className="btn btn-primary" onClick={() => setPicking(true)}>+ Add workspace</button></div>
              </Empty>
            </div>
          )}
          {workspaces.length > 0 && (
            <div className="sidebar-layout">
              <aside className="stack" style={{ gap: 8, alignSelf: 'start' }}>
                <div className="section-title" style={{ margin: '0 0 4px' }}>Your workspaces</div>
                {workspaces.map((w) => (
                  <button key={w.id} type="button" className={`ws-item${w.id === selected?.id ? ' on' : ''}`} onClick={() => select(w.id)}>
                    <b>{w.name}</b>
                    <span className="path faint">{w.script ? w.script.path : 'No script marked'}</span>
                  </button>
                ))}
              </aside>
              <div>{selected && (
                <WorkspaceDetail key={selected.id} id={selected.id} onError={setErr}
                  onRemoved={() => { setMsg(`${selected.name} removed.`); select(null); list.reload() }} />
              )}</div>
            </div>
          )}
        </>
      )}

      {picking && (
        <FolderPicker onCancel={() => setPicking(false)}
          onCreated={(w) => { setPicking(false); setMsg(`${w.name} added.`); list.reload(); select(w.id) }} />
      )}
      {disconnecting && (
        <Confirm title="Disconnect Google Drive?" confirmLabel="Disconnect" danger busy={busy}
          onConfirm={disconnect} onCancel={() => setDisconnecting(false)}>
          <p>Jobs can no longer copy workspace files or save results until you connect again. Your Drive files are not touched.</p>
        </Confirm>
      )}
    </>
  )
}
