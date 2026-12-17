import type { ReactNode } from 'react'
import type { LucideIcon } from 'lucide-react'
import { Link } from 'react-router-dom'
import ScenarioComparison from '../components/dashboard/ScenarioComparison'
import ExperimentEvidence from '../components/dashboard/ExperimentEvidence'

interface WorkspacePageProps {
  title: string
  description: string
  icon: LucideIcon
  available: string
  pending: string
  artifacts: string[]
  experiment?: boolean
  children?: ReactNode
  status?: string
}

export default function WorkspacePage({
  title,
  description,
  icon: Icon,
  available,
  pending,
  artifacts,
  experiment = false,
  children,
  status,
}: WorkspacePageProps) {
  return (
    <div className="workspace-page">
      <div className="page-heading">
        <div>
          <h1>{title}</h1>
          <p>{description}</p>
        </div>
      </div>

      {experiment && <><ScenarioComparison /><ExperimentEvidence /></>}
      {children}
      <section className="panel workspace-panel">
        <div className="workspace-heading">
          <Icon size={27} strokeWidth={1.7} aria-hidden="true" />
          <div>
            <h2>{experiment ? 'Testing workspace status' : 'Workspace status'}</h2>
            <p className="muted">{status ?? (experiment ? 'Read-only experiment reporting' : 'Integration coming soon')}</p>
          </div>
        </div>
        <dl className="workspace-details">
          <div>
            <dt>Available in the project</dt>
            <dd>{available}</dd>
          </div>
          <div>
            <dt>Repository artifacts (paths, not downloads)</dt>
            <dd>
              <ul className="artifact-list">
                {artifacts.map(path => <li key={path}><code>{path}</code></li>)}
              </ul>
            </dd>
          </div>
          <div>
            <dt>Not connected to this interface</dt>
            <dd>{pending}</dd>
          </div>
        </dl>
        <div className="workspace-footer">
          <Link to="/" className="secondary-button">Return to Overview</Link>
        </div>
      </section>
    </div>
  )
}
