// F3 · Secure Workspace Isolation & Host File-System Protection — Member-2 (Mehedi Hasan)
import WorkspaceSecurity from './WorkspaceSecurity'

export const routes = [
  // hosts see attempts on their nodes; researchers see attempts made by their own jobs
  { path: '/workspace-security', element: <WorkspaceSecurity />, capability: 'researcher', mode: 'host',
    nav: { label: 'Workspace Security', order: 40 } },
]
