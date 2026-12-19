// F1 · GPU Marketplace & Compute Node Management — Member-1 (Md. Shakibul Islam)
import Marketplace from './Marketplace'
import MyNodes from './MyNodes'
import NodeDetail from './NodeDetail'
import NodeForm from './NodeForm'
import HardwareVerification from './HardwareVerification'

export const routes = [
  { path: '/marketplace', element: <Marketplace />, capability: 'researcher', nav: { label: 'Marketplace', order: 10 } },
  { path: '/marketplace/:nodeId', element: <NodeDetail />, capability: 'researcher' },
  { path: '/host/nodes', element: <MyNodes />, capability: 'host', nav: { label: 'My Nodes', order: 10 } },
  { path: '/host/nodes/new', element: <NodeForm />, capability: 'host' },
  { path: '/host/nodes/:nodeId/edit', element: <NodeForm />, capability: 'host' },
  { path: '/host/nodes/:nodeId/verification', element: <HardwareVerification />, capability: 'host' },
]
