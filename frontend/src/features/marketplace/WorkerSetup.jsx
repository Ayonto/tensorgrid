import { useState } from 'react'
import { api, workerCommand } from '../../core/api'
import { Alert, CopyButton } from '../../core/ui'

export function DownloadAgent() {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const download = async () => {
    setError('')
    setBusy(true)
    try {
      const blob = await api('/nodes/worker-agent.zip', { download: true })
      if (blob.type !== 'application/zip') throw new Error('Could not load the worker ZIP.')
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.download = 'tensorgrid-agent.zip'
      link.href = url
      link.click()
      setTimeout(() => URL.revokeObjectURL(url), 1000)
    } catch (e) { setError(e.message) }
    finally { setBusy(false) }
  }
  return <div>
    <button type="button" className="btn btn-outline" disabled={busy} onClick={download}>
      <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none"
        stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
        <path d="M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5" />
      </svg>{busy ? 'Downloading…' : 'Download worker ZIP'}
    </button>
    <Alert onClose={() => setError('')}>{error}</Alert>
  </div>
}

function Command({ text }) {
  return <div className="command"><code>{text}</code><CopyButton text={text} /></div>
}

export default function WorkerSetup({ nodeId }) {
  const [secret, setSecret] = useState('')
  const [error, setError] = useState('')
  const [copied, setCopied] = useState(false)
  const [busy, setBusy] = useState(false)
  const readKey = async () => {
    setError('')
    setBusy(true)
    try {
      const nodes = await api('/nodes/mine')
      const key = nodes.find(n => String(n.id) === nodeId)?.agent_api_key
      if (!key) throw new Error('No key is available for this node.')
      try {
        await navigator.clipboard.writeText(key)
        setCopied(true)
      } catch {
        setSecret(key)
      }
    } catch (e) { setError(e.message) }
    finally { setBusy(false) }
  }
  return <aside className="hw-setup panel">
    <div className="panel-head"><h3>Connect the worker</h3></div>
    <div className="panel-body">
      <ol>
        <li><strong>Extract the agent</strong>
          <p>Use the host machine with Python 3.10+ and a working NVIDIA driver. Replace any older copy of the agent.</p>
          <DownloadAgent />
        </li>
        <li><strong>Install dependencies</strong>
          <p>Open a terminal in the extracted folder.</p>
          <Command text="python -m pip install -r requirements.txt" />
        </li>
        <li><strong>Connect node #{nodeId}</strong>
          <p>Run this command and paste the private key at the hidden prompt. Keep the terminal open. Jobs run in the training folder set under Edit specifications.</p>
          <Command text={workerCommand()} />
          <button type="button" className="btn-link" disabled={busy} onClick={readKey}>
            {copied ? 'Node key copied' : 'Copy node API key'}
          </button>
          {secret && <div><p>Clipboard access is unavailable. Copy the selected key manually.</p>
            <input aria-label="Node API key" className="input" value={secret} readOnly autoFocus onFocus={e => e.target.select()}
              onBlur={() => setSecret('')} /></div>}
          <Alert>{error}</Alert>
        </li>
      </ol>
    </div>
  </aside>
}
