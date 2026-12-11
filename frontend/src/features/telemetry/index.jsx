// F5 · Host Worker Agent & Hardware Telemetry — Member-2 (Mehedi Hasan)
import Telemetry from './Telemetry'

export const routes = [
  { path: '/host/telemetry', element: <Telemetry />, capability: 'host', nav: { label: 'Telemetry', order: 15 } },
]
