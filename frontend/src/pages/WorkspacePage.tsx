import type { LucideIcon } from 'lucide-react'
import { Link } from 'react-router-dom'
import ExperimentEvidence from '../components/dashboard/ExperimentEvidence'

interface WorkspacePageProps {
  title: string
  description: string
  icon: LucideIcon
  available: string
  pending: string
  experiment?: boolean
}

export default function WorkspacePage({
  title,
  description,
  icon: Icon,
  available,
  pending,
  experiment = false,
}: WorkspacePageProps) {
  return (
    <div className="workspace-page">
      <div className="page-heading">
        <div>
          <h1>{title}</h1>
          <p>{description}</p>
        </div>
        <span className="page-context">Private workspace</span>
      </div>

      <section className="panel workspace-panel">
        <div className="workspace-heading">
          <Icon size={27} strokeWidth={1.7} aria-hidden="true" />
          <div>
            <h2>{experiment ? 'Recorded evidence' : 'Workspace status'}</h2>
            <p className="muted">{experiment ? 'Read-only experiment reporting' : 'Integration coming soon'}</p>
          </div>
        </div>
        <dl className="workspace-details">
          <div>
            <dt>Available in the project</dt>
            <dd>{available}</dd>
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
      {experiment && <ExperimentEvidence />}
    </div>
  )
}
