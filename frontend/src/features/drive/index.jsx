// F6 · Workspace Management & Google Drive Integration — Member-3 (Junaed Ahmed)
import DriveCallback from './DriveCallback'
import Workspaces from './Workspaces'

export const routes = [
  { path: '/workspaces', element: <Workspaces />, capability: 'researcher', nav: { label: 'Workspaces', order: 25 } },
  // Google sends the researcher back here after they allow Drive access
  { path: '/drive/callback', element: <DriveCallback />, capability: 'researcher' },
]
