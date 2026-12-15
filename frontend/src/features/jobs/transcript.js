// F9 reads only named, numeric measurements printed by a training script.
// Keep the spelling and units of the value so 0.9 and 90% stay distinguishable.
const measurement = /(?:^|[\s,;|{[(])['"]?((?:(?:train(?:ing)?|valid(?:ation)?|val|eval|test)[_./-])?(?:loss|mlogloss|logloss|accuracy|acc|precision|recall|f1(?:_score)?|mae|rmse|mse|perplexity|lr|learning_rate))['"]?(?:\s*[:=]\s*|\s+)([+-]?(?:\d+(?:\.\d+)?|\.\d+)(?:e[+-]?\d+)?%?)(?=$|[\s,;|}\])])/gi

export function measurements(text) {
  const found = {}
  for (const [, key, value] of text.matchAll(measurement)) {
    if (Number.isFinite(Number(value.replace(/%$/, '')))) found[key.toLowerCase()] = value
  }
  return found
}

export function emptyLog() {
  return { rows: [], metrics: {}, pending: {}, cursor: 0, training: false }
}

// F8 can split long writes across API pages and interleave stdout and stderr.
// A newline or process exit makes a measurement final. Never parse pip output.
export function appendPage(previous, chunks, finished = false) {
  const log = { ...previous, rows: previous.rows.slice(), metrics: { ...previous.metrics },
    pending: { ...previous.pending } }

  function complete(stream) {
    const index = log.pending[stream]
    if (index === undefined) return
    delete log.pending[stream]
    const row = log.rows[index]
    if (!row.training) return
    for (const [key, value] of Object.entries(measurements(row.text))) {
      log.metrics[key] = { value, index }
    }
  }

  for (const { sequence, stream, content, created_at } of chunks) {
    if (sequence <= log.cursor) continue
    log.cursor = sequence
    if (stream === 'worker' && content.startsWith('Running ')) {
      complete('stdout')
      complete('stderr')
      log.training = true
    }
    const parts = content.split(/\r\n?|\n/)
    parts.forEach((part, i) => {
      const ended = i < parts.length - 1
      if (!ended && !part) return
      const text = part.replace(/\x1b\[[0-9;]*m/g, '')
      const index = log.pending[stream]
      if (index === undefined) {
        log.pending[stream] = log.rows.length
        log.rows.push({ stream, text, at: created_at, training: log.training && stream !== 'worker' })
      } else {
        const row = log.rows[index]
        log.rows[index] = { ...row, text: row.text + text }
      }
      if (ended) complete(stream)
    })
  }
  if (finished) Object.keys(log.pending).forEach(complete)
  return log
}
