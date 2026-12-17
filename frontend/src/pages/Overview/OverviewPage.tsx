import ScenarioComparison from '../../components/dashboard/ScenarioComparison'
import MetricCards from '../../components/dashboard/MetricCards'
import ComplianceSummary from '../../components/dashboard/ComplianceSummary'
import NetworkTopology from '../../components/dashboard/NetworkTopology'
import ExperimentEvidence from '../../components/dashboard/ExperimentEvidence'
import DataState from '../../components/dashboard/DataState'
import { useResource } from '../../hooks/useResource'
import { getPublicDashboardSummary } from '../../services/api'

import { formatUtcDate } from '../../utils/formatDate'

export default function OverviewPage() {
  const { resource, retry } = useResource(getPublicDashboardSummary)
  const summary = resource.status === 'success' ? resource.data : null

  return (
    <div className="overview-page">
      <div className="page-heading">
        <div>
          <h1>Project Overview</h1>
          <p>Configuration audit reports, declared topology and network experiment evidence.</p>
        </div>
      </div>

      <nav className="section-index" aria-label="Overview sections">
        <a href="#audit-history">Audit history</a>
        <a href="#network-topology">Network topology</a>
        <a href="#controlled-experiments">Controlled experiments</a>
        <a href="#baseline-experiment">Baseline experiment</a>
      </nav>

      <section id="audit-history" className="panel audit-overview" tabIndex={-1} aria-labelledby="audit-title" aria-busy={resource.status === 'loading'}>
        <div className="panel-heading">
          <div>
            <h2 id="audit-title">Configuration audit history</h2>
            <p className="muted">Historical audit runs, not live device status.</p>
          </div>
          <span className="audit-timestamp">Latest audit report: <strong>{formatUtcDate(summary?.latest_audit_at, true)}</strong></span>
        </div>
        {resource.status === 'loading' ? (
          <DataState kind="loading" message="Loading audit history" detail="Retrieving the public audit summary." />
        ) : resource.status === 'error' ? (
          <DataState kind="error" message="Audit summary could not be loaded" detail="The public summary API did not return usable data in time. Retry the request." onRetry={retry} />
        ) : !summary || summary.total_audits === 0 ? (
          <DataState kind="empty" message="No audit reports recorded" detail="The summary will appear when configuration audit evidence is available." onRetry={retry} />
        ) : (
          <div className="audit-overview-grid">
            <MetricCards summary={summary} />
            <ComplianceSummary summary={summary} />
          </div>
        )}
      </section>

      <NetworkTopology devices={null} />
      <ScenarioComparison />
      <ExperimentEvidence />
    </div>
  )
}
