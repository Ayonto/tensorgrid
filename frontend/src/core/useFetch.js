import { useCallback, useEffect, useState } from 'react'
import { api } from './api'

/** GET `path` (re-fetches when it changes). Returns { data, error, loading, reload, setData }. */
export function useFetch(path) {
  const [state, setState] = useState({ data: null, error: null, loading: true })
  const load = useCallback(async () => {
    if (!path) return
    setState((s) => ({ ...s, loading: true, error: null }))
    try {
      const data = await api(path)
      setState({ data, error: null, loading: false })
    } catch (e) {
      setState({ data: null, error: e.message, loading: false })
    }
  }, [path])
  useEffect(() => { load() }, [load])
  const setData = (fn) => setState((s) => ({ ...s, data: typeof fn === 'function' ? fn(s.data) : fn }))
  return { ...state, reload: load, setData }
}
