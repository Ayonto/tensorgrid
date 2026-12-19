// Every browser call goes to /api/* (proxied to FastAPI by Vite or Vercel)
// with the session token, and turns FastAPI errors into readable messages.
const TOKEN_KEY = 'tg_token'

// Hosted workers send checkpoints directly to Render. Local workers use Vite.
export function workerCommand() {
  const base = import.meta.env.VITE_WORKER_API_URL || window.location.origin + '/api'
  return `python agent.py --prompt-key --api ${base}`
}

export const tokenStore = {
  get() { try { return localStorage.getItem(TOKEN_KEY) } catch { return null } },
  set(t) { try { localStorage.setItem(TOKEN_KEY, t) } catch { /* private mode */ } },
  clear() { try { localStorage.removeItem(TOKEN_KEY) } catch { /* private mode */ } },
}

export class ApiError extends Error {
  constructor(status, message) {
    super(message)
    this.status = status
  }
}

function errorMessage(data, status) {
  const d = data?.detail
  if (typeof d === 'string') return d
  if (Array.isArray(d)) {
    // FastAPI 422: [{loc: ['body','phone'], msg: 'Value error, Enter a valid…'}]
    return d.map((e) => {
      const field = e.loc?.[e.loc.length - 1]
      const msg = String(e.msg || '').replace(/^Value error, /, '')
      return typeof field === 'string' ? `${field.replace(/_/g, ' ')}: ${msg}` : msg
    }).join(' · ')
  }
  if (status === 0) return 'Cannot reach the server. Is the backend running?'
  return `Request failed (${status}).`
}

export async function api(path, { method = 'GET', body, download = false } = {}) {
  const headers = {}
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  const token = tokenStore.get()
  if (token) headers.Authorization = `Bearer ${token}`
  let res
  try {
    res = await fetch(`/api${path}`, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) })
  } catch {
    throw new ApiError(0, errorMessage(null, 0))
  }
  if (download && res.ok) return res.blob()
  const data = await res.json().catch(() => null)
  if (!res.ok) {
    // the dev proxy answers 500/502/504 without a JSON body when the backend is down
    if (res.status >= 500 && data === null) throw new ApiError(res.status, 'The server is not responding. Is the backend running?')
    if (res.status === 401 && token) window.dispatchEvent(new Event('tg:session-ended'))
    throw new ApiError(res.status, errorMessage(data, res.status))
  }
  return data
}
