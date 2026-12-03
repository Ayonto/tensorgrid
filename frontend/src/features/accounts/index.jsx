// F2 · Role-Based Access Control & Multi-Capability Accounts — Member-3 (Junaed Ahmed)
import Account from './Account'
import AdminAccess from './AdminAccess'
import BecomeHost from './BecomeHost'

export const routes = [
  // every mode can open the account page (avatar menu → Account)
  { path: '/account', element: <Account />, capability: 'researcher', mode: 'any' },
  { path: '/account/become-host', element: <BecomeHost />, capability: 'researcher', mode: 'any' },
  { path: '/admin/access', element: <AdminAccess />, capability: 'admin', nav: { label: 'Users', order: 20 } },
]
