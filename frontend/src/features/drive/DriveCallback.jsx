import { useEffect, useRef } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { api } from '../../core/api'
import { Loading } from '../../core/ui'
import { redirectUri, takeDriveState } from './driveApi'

export default function DriveCallback() {
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const started = useRef(false)

  useEffect(() => {
    if (started.current) return
    started.current = true
    const back = (state) => navigate('/workspaces', { replace: true, state })
    const expected = takeDriveState()
    if (params.get('error')) {
      back({ error: params.get('error') === 'access_denied' ? 'Google Drive was not connected.' : 'Google Drive could not be connected. Try again.' })
      return
    }
    if (!params.get('code') || !expected || params.get('state') !== expected) {
      back({ error: 'The Google Drive connection could not be verified. Try again.' })
      return
    }
    api('/drive/connect', { method: 'POST', body: { code: params.get('code'), redirect_uri: redirectUri() } })
      .then((s) => back({ message: `Google Drive connected${s.google_email ? ` (${s.google_email})` : ''}.` }))
      .catch((e) => back({ error: e.message }))
  }, [params, navigate])

  return <Loading label="Connecting Google Drive…" />
}
