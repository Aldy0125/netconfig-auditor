import { Navigate, Route, Routes } from 'react-router-dom'
import {
  Blocks,
  DatabaseBackup,
  FlaskConical,
  GitBranch,
  ScanSearch,
  Workflow,
} from 'lucide-react'

import MainLayout from './layouts/MainLayout'
import OverviewPage from './pages/Overview/OverviewPage'
import WorkspacePage from './pages/WorkspacePage'

const isPublicMode = import.meta.env.VITE_APP_MODE !== 'private'

export default function App() {
  return (
    <Routes>
      <Route element={<MainLayout />}>
        <Route index element={<OverviewPage />} />

        {!isPublicMode && (
          <>
        <Route
          path="infrastructure"
          element={
            <WorkspacePage
              title="Infrastructure as Code"
              description="Manage the declared network topology, devices, inventories and configuration templates."
              icon={Blocks}
              note="The device inventory API is available. Topology editing, inventory management and template workflows will be implemented in this workspace."
            />
          }
        />

        <Route
          path="automation"
          element={
            <WorkspacePage
              title="Configuration Automation"
              description="Manage Ansible playbooks, automation jobs and controlled execution."
              icon={Workflow}
              note="Playbook execution, job approval and execution history require dedicated backend integration before they can be operated from this interface."
            />
          }
        />

        <Route
          path="audit"
          element={
            <WorkspacePage
              title="Validation & Audit"
              description="Review compliance, configuration differences, drift and audit evidence."
              icon={ScanSearch}
              note="Dashboard summary, audit history and audit detail APIs are already available. The detailed audit workspace will be implemented next."
            />
          }
        />

        <Route
          path="backup"
          element={
            <WorkspacePage
              title="Backup & Restoration"
              description="Manage configuration backups, restoration and recovery verification."
              icon={DatabaseBackup}
              note="The existing backup engine and playbooks will be connected here after their API workflows are defined."
            />
          }
        />

        <Route
          path="testing"
          element={
            <WorkspacePage
              title="Automated Testing"
              description="Run consistency checks, network performance tests and failure recovery experiments."
              icon={FlaskConical}
              note="Experiment execution and result ingestion will be connected to actual test evidence. No simulated measurement values are displayed."
            />
          }
        />

        <Route
          path="version-control"
          element={
            <WorkspacePage
              title="Version Control"
              description="Track repository state, commits, branches and configuration changes."
              icon={GitBranch}
              note="Repository information will be connected to Git data. The interface will not fabricate commit history or repository status."
            />
          }
        />

          </>
        )}

        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}
