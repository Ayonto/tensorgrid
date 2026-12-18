// F2 · Role-Based Access Control & Multi-Capability Accounts — Member-3 (Junaed Ahmed)
import Account from './Account'
import AdminAccess from './AdminAccess'
import BecomeHost from './BecomeHost'

import { Overview, Monitor, UserDetails } from './Monitoring'

export const routes = [
  { path: '/admin/overview', element: <Overview />, capability: 'admin', nav: { label: 'Overview', order: 5 } },
  { path: '/admin/users/:id', element: <UserDetails />, capability: 'admin' },
  ...['Nodes', 'Jobs', 'Complaints'].map((label, i) => ({
    path: '/admin/' + label.toLowerCase(), capability: 'admin',
    element: <Monitor key={label} label={label} />, nav: { label, order: 30 + i * 10 },
  })),
  // every mode can open the account page (avatar menu → Account)
  { path: '/account', element: <Account />, capability: 'researcher', mode: 'any' },
  { path: '/account/become-host', element: <BecomeHost />, capability: 'researcher', mode: 'any' },
  { path: '/admin/access', element: <AdminAccess />, capability: 'admin', nav: { label: 'Users', order: 20 } },
]
