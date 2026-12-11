import { api, tokenStore } from '../../core/api'

const STATE_KEY = 'tg_drive_state'
export const redirectUri = () => `${window.location.origin}/drive/callback`

/** Send the researcher to Google's consent page. */
export async function startDriveConnect() {
  const { url, state } = await api(`/drive/auth-url?redirect_uri=${encodeURIComponent(redirectUri())}`)
  try { sessionStorage.setItem(STATE_KEY, state) } catch { /* private mode */ }
  window.location.assign(url)
}

/** The state we sent to Google (read once). */
export function takeDriveState() {
  try {
    const s = sessionStorage.getItem(STATE_KEY)
    sessionStorage.removeItem(STATE_KEY)
    return s
  } catch {
    return null
  }
}

/** Download a saved result file through the API (the browser never holds Google tokens). */
export async function downloadResult(id, filename) {
  const res = await fetch(`/api/workspaces/results/${id}/download`, {
    headers: { Authorization: `Bearer ${tokenStore.get()}` },
  })
  if (!res.ok) {
    const data = await res.json().catch(() => null)
    throw new Error(typeof data?.detail === 'string' ? data.detail : 'The download failed. Try again.')
  }
  const url = URL.createObjectURL(await res.blob())
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 2000)
}

export function fileSize(bytes) {
  if (!bytes) return '—'
  const units = ['B', 'KB', 'MB', 'GB']
  let v = bytes
  let i = 0
  while (v >= 1024 && i < units.length - 1) { v /= 1024; i += 1 }
  return `${v.toFixed(v < 10 && i ? 1 : 0)} ${units[i]}`
}
