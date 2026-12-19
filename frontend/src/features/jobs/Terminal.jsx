import { useEffect, useMemo, useRef, useState } from 'react'
import { api } from '../../core/api'
import { toDate } from '../../core/format'
import { Alert } from '../../core/ui'
import { appendPage, emptyLog } from './transcript'

const PAGE = 300
const time = new Intl.DateTimeFormat('en-GB', { timeStyle: 'medium' })

function useLog(id, live) {
  const current = useRef(emptyLog())
  const [log, setLog] = useState(current.current)
  const [error, setError] = useState(null)
  const [caughtUp, setCaughtUp] = useState(false)
  useEffect(() => {
    let closed = false
    let timer
    setCaughtUp(false)
    async function read() {
      try {
        const page = await api('/jobs/' + id + '/logs?after=' + current.current.cursor)
        if (closed) return
        if (page.chunks.length || !live) {
          current.current = appendPage(current.current, page.chunks, !live && !page.more)
          setLog(current.current)
        }
        setCaughtUp(!page.more)
        setError(null)
        if (page.more || live) timer = setTimeout(read, page.more ? 0 : 1500)
      } catch (e) {
        if (closed) return
        setError(e.message)
        if (e.status !== 403 && e.status !== 404) timer = setTimeout(read, 4000)
      }
    }
    read()
    return () => { closed = true; clearTimeout(timer) }
  }, [id, live])
  return { ...log, caughtUp, error }
}

function downloadLog(id, rows) {
  const file = new Blob(rows.map(row => '[' + toDate(row.at).toISOString() + '] ' + row.stream + '  ' + row.text + '\n'),
    { type: 'text/plain;charset=utf-8' })
  const link = document.createElement('a')
  link.href = URL.createObjectURL(file)
  link.download = 'tensorgrid-job-' + id + '.log'
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 2000)
}

export default function Terminal({ id, live, connected }) {
  const { rows, metrics, caughtUp, error } = useLog(id, live)
  const [query, setQuery] = useState('')
  const [wrap, setWrap] = useState(true)
  const [follow, setFollow] = useState(live)
  const [start, setStart] = useState(0)
  const [focus, setFocus] = useState(null)
  const consoleRef = useRef(null)
  const matches = useMemo(() => {
    const q = query.trim().toLowerCase()
    return q ? rows.filter(row => row.stream.includes(q) || row.text.toLowerCase().includes(q)) : rows
  }, [rows, query])
  const offset = follow ? Math.max(0, matches.length - PAGE) : start
  const end = Math.min(offset + PAGE, matches.length)
  const jump = (index, target = null) => {
    setFollow(false)
    setStart(index)
    setFocus(target)
    consoleRef.current.scrollTop = 0
  }
  const showSource = (index) => {
    setQuery('')
    jump(Math.max(0, index - 3), index)
    consoleRef.current.focus({ preventScroll: true })
  }
  useEffect(() => {
    const box = consoleRef.current
    if (follow) box.scrollTop = box.scrollHeight
    else if (focus != null) box.querySelector('.source')?.scrollIntoView({ block: 'nearest' })
  }, [follow, focus, rows, wrap])

  return (
    <section className="panel studio-terminal">
      <div className="panel-head">
        <h3>{live ? 'Live terminal' : 'Execution log'}</h3>
        {live && connected && caughtUp && !error && <span className="studio-live">Live</span>}
        <button className="btn btn-outline btn-sm actions" disabled={!rows.length || !caughtUp || !!error}
          onClick={() => downloadLog(id, rows)}>Download logs</button>
      </div>
      <div className="terminal-tools">
        <input type="search" className="input" aria-label="Filter output" placeholder="Filter output…"
          value={query} onChange={e => { setQuery(e.target.value); jump(0) }} />
        <button className={'chip sm' + (follow ? ' on' : '')} aria-pressed={follow}
          onClick={() => { setStart(offset); setFocus(null); setFollow(!follow) }}>Follow</button>
        <button className={'chip sm' + (wrap ? ' on' : '')} aria-pressed={wrap}
          onClick={() => setWrap(!wrap)}>Wrap</button>
      </div>
      {error && <Alert>Log refresh failed. {error}</Alert>}
      <div className={'console studio-log' + (wrap ? ' wrap-lines' : '')} ref={consoleRef}
        tabIndex={0} role="log" aria-live="off" aria-label="Process output">
        {!matches.length && <span>{!caughtUp ? 'Reading logs…' : query ? 'No matching output.'
          : live ? 'Waiting for worker output…' : 'No output was recorded.'}</span>}
        {matches.slice(offset, end).map((row, i) => (
          <div key={offset + i} className={'log-row ' + row.stream + (offset + i === focus ? ' source' : '')}>
            <time className="t" title={toDate(row.at).toLocaleString()}>{time.format(toDate(row.at))}</time>
            <b className={row.stream === 'stderr' ? 'e' : row.stream === 'worker' ? 'i' : 'g'}>{row.stream}</b><span>{row.text}</span>
          </div>
        ))}
      </div>
      {matches.length > PAGE && <div className="terminal-pages">
        <button className="btn-link" disabled={!offset} onClick={() => jump(Math.max(0, offset - PAGE))}>Earlier</button>
        <span>{offset + 1}–{end} of {matches.length}</span>
        <button className="btn-link" disabled={end === matches.length} onClick={() => jump(end)}>Later</button>
      </div>}
      {Object.keys(metrics).length > 0 && (
        <div className="studio-metrics">
          <div className="between wrap"><h3>Training metrics</h3><small>Choose a value to see its log line</small></div>
          <div>{Object.entries(metrics).map(([key, { value, index }]) => (
            <button key={key} title={'Show log line ' + (index + 1)} onClick={() => showSource(index)}>
              <span>{key}</span><strong>{value}</strong>
            </button>
          ))}</div>
        </div>
      )}
    </section>
  )
}
