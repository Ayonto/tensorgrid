import { useEffect, useRef, useState } from 'react'

const H = 150
const M = { top: 12, right: 10, bottom: 22, left: 38 }
const hhmm = (d) => d.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' })

function useWidth() {
  const ref = useRef(null)
  const [width, setWidth] = useState(0)
  useEffect(() => {
    if (!ref.current) return undefined
    const ro = new ResizeObserver(([e]) => setWidth(Math.floor(e.contentRect.width)))
    ro.observe(ref.current)
    return () => ro.disconnect()
  }, [])
  return [ref, width]
}

/** One metric over time. points: [{t: Date, v: number}]. Gaps longer than gapMs break the line. */
export default function LineChart({ title, points, yMax, unit, digits = 0, limit, gapMs, from, to }) {
  const [ref, width] = useWidth()
  const [hover, setHover] = useState(null)
  const w = Math.max(width - M.left - M.right, 10)
  const h = H - M.top - M.bottom
  const top = Math.max(yMax || 0, limit ? limit * 1.08 : 0, ...points.map((p) => p.v), 1)
  const t0 = from.getTime()
  const span = Math.max(to.getTime() - t0, 1)
  const x = (t) => M.left + ((t.getTime() - t0) / span) * w
  const y = (v) => M.top + h - (Math.min(v, top) / top) * h
  const fmt = (v) => `${v.toFixed(digits)}${unit}`

  // split into runs wherever the agent stopped reporting
  const runs = []
  points.forEach((p, i) => {
    if (i === 0 || (gapMs && p.t - points[i - 1].t > gapMs)) runs.push([])
    runs[runs.length - 1].push(p)
  })
  const line = (run) => run.map((p, i) => `${i ? 'L' : 'M'}${x(p.t).toFixed(1)},${y(p.v).toFixed(1)}`).join('')
  const area = (run) => `${line(run)}L${x(run[run.length - 1].t).toFixed(1)},${M.top + h}L${x(run[0].t).toFixed(1)},${M.top + h}Z`

  const onMove = (e) => {
    if (!points.length) return
    const box = e.currentTarget.getBoundingClientRect()
    const t = t0 + ((e.clientX - box.left - M.left) / w) * span
    let best = points[0]
    for (const p of points) if (Math.abs(p.t - t) < Math.abs(best.t - t)) best = p
    setHover(best)
  }
  const last = points[points.length - 1]
  const ticks = [0, top / 2, top]

  return (
    <div className="chart">
      <div className="chart-head">
        <span>{title}</span>
        <b className="num">{last ? fmt(last.v) : '—'}</b>
      </div>
      <div ref={ref} className="chart-body" aria-label={`${title}: ${points.length} reports`}>
        {width > 0 && (
          <svg width={width} height={H} role="img" onMouseMove={onMove} onMouseLeave={() => setHover(null)}>
            {ticks.map((v) => (
              <g key={v}>
                <line x1={M.left} x2={M.left + w} y1={y(v)} y2={y(v)} className="chart-grid" />
                <text x={M.left - 6} y={y(v) + 4} textAnchor="end" className="chart-tick">{v.toFixed(top < 10 ? 1 : 0)}</text>
              </g>
            ))}
            <text x={M.left} y={H - 5} className="chart-tick">{hhmm(from)}</text>
            <text x={M.left + w} y={H - 5} textAnchor="end" className="chart-tick">{hhmm(to)}</text>
            {limit != null && (
              <g>
                <line x1={M.left} x2={M.left + w} y1={y(limit)} y2={y(limit)} className="chart-limit" />
                <text x={M.left + w} y={y(limit) - 5} textAnchor="end" className="chart-tick">limit {fmt(limit)}</text>
              </g>
            )}
            {runs.map((run) => (
              <g key={run[0].t.getTime()}>
                {run.length > 1 && <path d={area(run)} className="chart-area" />}
                {run.length > 1
                  ? <path d={line(run)} className="chart-line" />
                  : <circle cx={x(run[0].t)} cy={y(run[0].v)} r={3} className="chart-dot" />}
              </g>
            ))}
            {hover && (
              <g>
                <line x1={x(hover.t)} x2={x(hover.t)} y1={M.top} y2={M.top + h} className="chart-cross" />
                <circle cx={x(hover.t)} cy={y(hover.v)} r={4.5} className="chart-hover-dot" />
              </g>
            )}
            <rect x={M.left} y={M.top} width={w} height={h} fill="transparent" />
          </svg>
        )}
        {hover && (
          <div className="chart-tip" style={{ left: Math.min(Math.max(x(hover.t), 60), width - 60), top: y(hover.v) - 12 }}>
            <b>{fmt(hover.v)}</b><span>{hover.t.toLocaleTimeString('en-GB')}</span>
          </div>
        )}
        {points.length === 0 && <div className="chart-empty">No reports in this period</div>}
      </div>
    </div>
  )
}
