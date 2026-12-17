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
import InfrastructureInventory from './components/dashboard/InfrastructureInventory'
import AutomationPlan from './components/dashboard/AutomationPlan'
import AuditBrowser from './components/dashboard/AuditBrowser'
import BackupBrowser from './components/dashboard/BackupBrowser'
import ReleaseEvidence from './components/dashboard/ReleaseEvidence'
import RevisionPanel from './components/dashboard/RevisionPanel'

const isPublicMode = import.meta.env.VITE_APP_MODE !== 'private'

export default function App() {
  return (
    <Routes>
      <Route element={<MainLayout />}>
        <Route index element={<OverviewPage />} />
        {!isPublicMode && (
          <>
            <Route path="infrastructure" element={
              <WorkspacePage
                title="Infrastructure as Code"
                description="Declared topology, device inventory and configuration templates."
                icon={Blocks}
                available="The Containerlab topology, configuration templates and private device inventory API."
                artifacts={['topology/three-node/nca-three-node.clab.yml', 'configs/desired/three-node/']}
                pending="Topology editing, template management and configuration execution are not connected. Inventory is read-only and requires authentication."
                status="Authenticated read-only inventory"
              >
                <InfrastructureInventory />
              </WorkspacePage>
            } />
            <Route path="automation" element={
              <WorkspacePage
                title="Configuration Automation"
                description="Controlled configuration changes using Ansible."
                icon={Workflow}
                available="Three-router Ansible configuration and verified read-back are documented in the repository."
                artifacts={['ansible/playbooks/configure_three_node.yml', 'ansible/playbooks/collect_frr_evidence.yml']}
                pending="Remote execution, job approval and execution history remain unconnected. Run reviewed commands only on the authorized lab host."
                status="Local command preparation"
              >
                <AutomationPlan />
              </WorkspacePage>
            } />
            <Route path="audit" element={
              <WorkspacePage
                title="Validation & Audit"
                description="Compliance, configuration differences and audit evidence."
                icon={ScanSearch}
                available="The public historical summary and authenticated audit history and detail APIs."
                artifacts={['scripts/config_audit/compare_frr_config.py', 'scripts/config_audit/report_generator.py']}
                pending="Audit browsing is read-only. New audit execution and remediation are not connected."
                status="Authenticated audit history"
              >
                <AuditBrowser />
              </WorkspacePage>
            } />
            <Route path="backup" element={
              <WorkspacePage
                title="Backup & Restoration"
                description="Configuration backups, integrity checks and recovery evidence."
                icon={DatabaseBackup}
                available="The backup engine, integrity verification, sandbox restoration and private backup metadata API."
                artifacts={['ansible/playbooks/collect_frr_backup.yml', 'scripts/config_audit/backup.py', 'scripts/config_audit/restore.py']}
                pending="Backup capture and restoration execution are not connected. Sandbox restoration is not live router restoration."
                status="Authenticated backup metadata"
              >
                <BackupBrowser />
              </WorkspacePage>
            } />
            <Route path="testing" element={
              <WorkspacePage
                title="Automated Testing"
                description="Recorded network experiments and test evidence."
                icon={FlaskConical}
                available="Recorded three-scenario comparisons and the normal-operation public API baseline."
                artifacts={['reports/experiments/normal-operation/20261209/report.md', 'reports/experiments/three-scenarios/20261215/report.md']}
                pending="The controlled three-scenario comparison uses published aggregate evidence. Live test execution and automated result ingestion are not connected."
                experiment
              >
                <ReleaseEvidence />
              </WorkspacePage>
            } />
            <Route path="version-control" element={
              <WorkspacePage
                title="Version Control"
                description="Track source code and configuration changes."
                icon={GitBranch}
                available="Git and GitHub source control for the project."
                artifacts={['README.md', '.gitignore']}
                pending="Live repository state, private commit history, branch management and push operations are not connected."
                status="Checkout revision and repository navigation"
              >
                <RevisionPanel />
              </WorkspacePage>
            } />
          </>
        )}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}
