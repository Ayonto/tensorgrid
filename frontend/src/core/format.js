// The API sends naive UTC timestamps (no "Z"); treat them as UTC.
export function toDate(s) {
  if (!s) return null
  return new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(s) ? s : `${s}Z`)
}

export function timeAgo(s) {
  const d = toDate(s)
  if (!d) return '—'
  const sec = Math.round((Date.now() - d.getTime()) / 1000)
  if (sec < 60) return 'Just now'
  if (sec < 3600) return `${Math.floor(sec / 60)} min ago`
  if (sec < 86400) return `${Math.floor(sec / 3600)} h ago`
  if (sec < 86400 * 30) {
    const days = Math.floor(sec / 86400)
    return `${days} day${days === 1 ? '' : 's'} ago`
  }
  return d.toLocaleDateString()
}

export const monthYear = (s) => toDate(s)?.toLocaleDateString('en-GB', { month: 'short', year: 'numeric' }) ?? '—'
export const dateTime = (s) => toDate(s)?.toLocaleString('en-GB', { dateStyle: 'medium', timeStyle: 'short' }) ?? '—'
export function bdt(n) {
  const amount = Number(n || 0)
  return '৳' + amount.toLocaleString('en-US', {
    minimumFractionDigits: Number.isInteger(amount) ? 0 : 2, maximumFractionDigits: 2,
  })
}

export function initials(name = '') {
  return name.split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0].toUpperCase()).join('') || '?'
}
