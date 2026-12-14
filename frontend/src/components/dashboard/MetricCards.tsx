import type { DashboardSummary } from '../../types/api'

export default function MetricCards({ summary }: { summary: DashboardSummary }) {
  const number = new Intl.NumberFormat('en-US')
  const score = summary.average_compliance_score_percent
  return (
    <div className="audit-focus">
      <div className="primary-metric">
        <span className="metric-label">Audit reports with configuration drift</span>
        <strong className={summary.status_counts.drift > 0 ? 'metric-value text-drift' : 'metric-value'}>
          {number.format(summary.status_counts.drift)}
        </strong>
        <span className="muted">of {number.format(summary.total_audits)} recorded audit reports</span>
      </div>
      <dl className="audit-secondary">
        <div>
          <dt>Average compliance score</dt>
          <dd>{score == null ? 'Not available' : `${score.toFixed(2)}%`}</dd>
        </div>
        <div>
          <dt>Devices with audit history</dt>
          <dd>{number.format(summary.devices_with_history)}</dd>
        </div>
      </dl>
    </div>
  )
}
