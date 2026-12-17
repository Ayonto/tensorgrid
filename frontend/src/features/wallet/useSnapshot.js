import { useCallback, useEffect, useState } from 'react'
import { api } from '../../core/api'

// Refresh related panels together. A mutation invalidates any pre-mutation poll.
export function useSnapshot(paths, interval = 15000) {
  const key = JSON.stringify(paths)
  const [state, setState] = useState({})
  const [attempt, setAttempt] = useState(0)
  const reload = useCallback(() => setAttempt(n => n + 1), [])
  useEffect(() => {
    let closed = false, timer
    const urls = JSON.parse(key)
    async function refresh() {
      try {
        const data = await Promise.all(urls.map(url => api(url)))
        if (!closed) setState({ key, data })
      } catch (e) {
        if (!closed) setState(old => ({ key, data: old.key === key ? old.data : null, error: e.message }))
      }
      if (!closed && interval) timer = setTimeout(refresh, interval)
    }
    refresh()
    window.addEventListener('focus', reload)
    window.addEventListener('tg:escrow', reload)
    return () => {
      closed = true
      clearTimeout(timer)
      window.removeEventListener('focus', reload)
      window.removeEventListener('tg:escrow', reload)
    }
  }, [key, attempt, interval, reload])
  return { ...(key === state.key ? state : {}), reload }
}
