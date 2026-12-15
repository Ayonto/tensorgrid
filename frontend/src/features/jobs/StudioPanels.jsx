import { useState } from 'react'
import { bdt, dateTime, toDate } from '../../core/format'
import { Alert } from '../../core/ui'
import { downloadResult, fileSize } from '../drive/driveApi'
import { duration } from './MyJobs'

const number = new Intl.NumberFormat('en-US', { maximumFractionDigits: 2 })
const amount = value => value == null ? '—' : bdt(value)

export function RentalSummary({ data, now, remaining, live }) {
  const { job, rental, telemetry } = data
  const billing = rental?.billing
  const seconds = live && job.started_at
    ? Math.max(0, Math.floor((now - toDate(job.started_at)) / 1000)) : job.duration_seconds
  const age = telemetry && Math.max(0, Math.floor((now - toDate(telemetry.at)) / 1000))
  const stale = age != null && age > data.offline_after_seconds
  return (
    <div className="studio-stats">
      <div className="kpi">
        <div className="label">Job runtime</div>
        <div className="val num">{job.started_at ? duration(seconds) : '—'}</div>
        <small>{job.started_at ? 'Started ' + dateTime(job.started_at) : live ? 'Awaiting worker' : 'Never started'}</small>
      </div>
      <div className="kpi">
        <div className="label">{live ? 'Rental remaining' : 'Job ended'}</div>
        <div className="val num">{live ? (remaining == null ? '—' : duration(remaining))
          : toDate(job.finished_at)?.toLocaleTimeString('en-GB') ?? '—'}</div>
        {!live && job.finished_at && <small>{toDate(job.finished_at).toLocaleDateString('en-GB', { dateStyle: 'medium' })} · </small>}
        <small>{rental ? rental.hours + 'h booked at ' + bdt(rental.locked_rate) + '/hr' : 'Rental unavailable'}</small>
      </div>
      <div className="kpi">
        <div className="label">{billing?.settled ? 'Rental charged' : 'Rental cost · estimate'}</div>
        <div className="val num">{amount(billing?.amount)}</div>
        <small>{billing ? (billing.settled ? billing.minutes + ' min billed' :
          billing.minutes + ' full min through ' + toDate(billing.through).toLocaleTimeString('en-GB')) : 'No verified billing data'}</small>
      </div>
      <div className="kpi">
        <div className="label">{live ? 'Worker heartbeat' : 'Exit code'}</div>
        <div className="val num">{live ? (telemetry ? age + 's ago' : '—') : job.exit_code ?? '—'}</div>
        <small>{live ? (!telemetry ? 'No report during this job' : stale ? 'Report overdue' : 'Last node report')
          : job.exit_code != null ? 'Python process' : 'No exit code reported'}</small>
      </div>
    </div>
  )
}

function Gauge({ title, value, total = 100, unit = '%' }) {
  const usage = total > 0 ? Math.min(100, Math.max(0, value * 100 / total)) : 0
  return (
    <div className="gauge">
      <div className="between"><span>{title}</span>
        <b>{number.format(value)}{unit === ' GB' && ' / ' + number.format(total)}{unit}</b></div>
      <div className="meter" aria-hidden="true"><span style={{ width: usage + '%' }} /></div>
    </div>
  )
}

export function Telemetry({ data, now, live }) {
  const { telemetry: sample } = data
  const stale = sample && now - toDate(sample.at) > data.offline_after_seconds * 1000
  return (
    <section className="panel studio-telemetry">
      <div className="panel-head">
        <h3>Node telemetry</h3>
        {sample?.simulated && <span className="badge busy">Simulated</span>}
        {sample && (!live || stale) && <span className="badge off">{live ? 'Stale' : 'Last report'}</span>}
      </div>
      <div className="panel-body stack">
        {sample ? <>
          <Gauge title="GPU usage" value={sample.gpu_util_pct} />
          <Gauge title="VRAM" value={sample.vram_used_gb} total={sample.vram_total_gb} unit=" GB" />
          <div className="gauge"><div className="between"><span>GPU temperature</span>
            <b>{number.format(sample.gpu_temp_c)}°C</b></div></div>
          <Gauge title="CPU usage" value={sample.cpu_util_pct} />
          <Gauge title="System RAM" value={sample.ram_used_gb} total={sample.ram_total_gb} unit=" GB" />
          <small>Worker report · {dateTime(sample.at)}{sample.simulated && ' · Simulated readings'}</small>
        </> : <small>{live ? 'Waiting for the first worker report during this run.' : 'No worker sample available for this run.'}</small>}
      </div>
    </section>
  )
}

export function Results({ files, job, live }) {
  const [downloading, setDownloading] = useState(null)
  const [problem, setProblem] = useState(null)
  const download = async (file) => {
    setProblem(null)
    setDownloading(file.id)
    try {
      await downloadResult(file.id, file.path.split('/').pop())
    } catch (e) {
      setProblem(e.message)
    } finally {
      setDownloading(null)
    }
  }
  return (
    <section className="panel studio-results">
      <div className="panel-head">
        <h3>Outputs &amp; checkpoints</h3>
        {files.length > 0 && <span className="badge ok">{files.length} saved to Drive</span>}
      </div>
      <div className="panel-body">
        <div className="result-folders">
          <span>Outputs <code>./{job.output_dir}</code></span>
          <span>Checkpoints <code>./{job.checkpoint_dir}</code></span>
        </div>
        {problem && <Alert onClose={() => setProblem(null)}>{problem}</Alert>}
        {!files.length && <p>{live
          ? 'Files appear here as the worker uploads them to Google Drive at the end of the run.'
          : 'No files were saved to Google Drive for this job.'}</p>}
        {files.map(file => (
          <div className="studio-file" key={file.id}>
            <div><code>{file.path}</code>
              <small>{file.kind === 'checkpoint' ? 'Checkpoint' : 'Output'} · {file.size_bytes === 0 ? '0 B' : fileSize(file.size_bytes)}</small>
            </div>
            {file.drive_link && <a className="btn btn-ghost btn-sm" href={file.drive_link} target="_blank" rel="noreferrer">Open in Drive</a>}
            <button className="btn btn-outline btn-sm" disabled={downloading != null} onClick={() => download(file)}>
              {downloading === file.id ? 'Downloading…' : 'Download'}
            </button>
          </div>
        ))}
      </div>
    </section>
  )
}
