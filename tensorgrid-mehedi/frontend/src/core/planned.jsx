// Top-bar tabs from the Figma designs whose features are built in later modules.
// They show in the bar but do nothing when clicked. Once a feature folder
// registers a real tab with the same label in the same mode, that one is used instead.
export const PLANNED_TABS = [
  { mode: 'researcher', label: 'Rentals', order: 20 },
  { mode: 'researcher', label: 'My Jobs', order: 30 },
  { mode: 'researcher', label: 'Wallet', order: 40 },
  { mode: 'host', label: 'Pricing & Rentals', order: 20 },
  { mode: 'host', label: 'Earnings', order: 30 },
  { mode: 'admin', label: 'Overview', order: 5 },
  { mode: 'admin', label: 'Nodes', order: 30 },
  { mode: 'admin', label: 'Jobs', order: 40 },
  { mode: 'admin', label: 'Complaints', order: 50 },
]
