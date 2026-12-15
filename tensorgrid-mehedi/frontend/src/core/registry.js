import { PLANNED_TABS } from './planned'

// Each feature folder (src/features/<name>/index.jsx) exports `routes`.
// Whichever feature folders exist in this copy are picked up automatically —
// a member's copy has only their folders, the merged app has all of them.
//
// route = { path, element, capability: 'researcher'|'host'|'admin',
//           mode?: which top-bar mode it belongs to (defaults to capability),
//           nav?: { label, order } }
const modules = import.meta.glob('../features/*/index.jsx', { eager: true })

export const ROUTES = Object.values(modules)
  .flatMap((m) => m.routes || [])
  .map((r) => ({ ...r, mode: r.mode || r.capability }))

/** Top-bar tabs for a mode: built pages (with a path) + not-yet-built tabs (no path). */
export const navFor = (mode) => {
  const built = ROUTES.filter((r) => r.nav && r.mode === mode)
    .map((r) => ({ path: r.path, label: r.nav.label, order: r.nav.order }))
  const labels = new Set(built.map((t) => t.label))
  const planned = PLANNED_TABS.filter((t) => t.mode === mode && !labels.has(t.label))
  return [...built, ...planned].sort((a, b) => a.order - b.order)
}

export const hasRoute = (path) => ROUTES.some((r) => r.path === path)
