// F8 · Job submission and training execution — Member 1
import MyJobs from './MyJobs'
import NewJob from './NewJob'
import JobDetail from './JobDetail'
import JobQueue from './JobQueue'
import './jobs.css'

export const routes = [
  { path: '/jobs', element: <MyJobs />, capability: 'researcher', nav: { label: 'My Jobs', order: 30 } },
  { path: '/jobs/new', element: <NewJob />, capability: 'researcher' },
  { path: '/jobs/queue', element: <JobQueue />, capability: 'researcher' },
  { path: '/jobs/:jobId', element: <JobDetail />, capability: 'researcher' },
]
