import type { DashboardSummary } from '../../types/api'

export default function ComplianceSummary({ summary }: { summary: DashboardSummary }) {
  const distribution = [
    { label: 'Compliant', count: summary.status_counts.compliant, tone: 'compliant' },
    { label: 'Drift', count: summary.status_counts.drift, tone: 'drift' },
    { label: 'Invalid', count: summary.status_counts.invalid, tone: 'invalid' },
  ]

  return (
    <div className="compliance-summary">
      <h3>Audit report distribution</h3>
      <p className="muted">Counts include multiple report versions of the same run.</p>
      <div className="distribution">
        {distribution.map(({ label, count, tone }) => (
          <div className="distribution-row" key={tone}>
            <div className="distribution-label">
              <span>{label}</span>
              <strong className={`text-${tone}`}>{count.toLocaleString('en-US')}</strong>
            </div>
            <div className="bar-track" aria-hidden="true">
              <div className={`bar-fill fill-${tone}`} style={{ width: `${summary.total_audits > 0 ? (count / summary.total_audits) * 100 : 0}%` }} />
            </div>
          </div>
        ))}
      </div>
      <p className="muted distribution-note">The average score measures configuration matching across reports, not the share of compliant reports or coverage of the declared topology.</p>
    </div>
  )
}
