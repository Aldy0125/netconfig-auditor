import { ShieldCheck } from 'lucide-react'
import {
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
} from 'recharts'
import type { DashboardSummary } from '../../types/api'

type ComplianceSummaryProps = {
  summary: DashboardSummary | null
}

export default function ComplianceSummary({
  summary,
}: ComplianceSummaryProps) {
  const chartData = summary
    ? [
        { name: 'Compliant', value: summary.status_counts.compliant, color: '#15966a' },
        { name: 'Drift', value: summary.status_counts.drift, color: '#e5a33a' },
        { name: 'Invalid', value: summary.status_counts.invalid, color: '#df5c62' },
      ].filter((item) => item.value > 0)
    : []

  const averageScore = summary?.average_compliance_score_percent
  const compliantShare = summary && summary.total_audits > 0
    ? (100 * summary.status_counts.compliant) / summary.total_audits
    : null

  return (
    <section className="panel compliance-panel">
      <div className="panel-heading">
        <div className="panel-title">
          <div className="panel-icon green">
            <ShieldCheck size={19} />
          </div>
          <div>
            <h2>Compliance Summary</h2>
            <p>Historical audit distribution</p>
          </div>
        </div>
      </div>

      <div className="compliance-content">
        <div className="compliance-chart">
          {chartData.length > 0 ? (
            <>
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={chartData}
                    dataKey="value"
                    nameKey="name"
                    innerRadius={52}
                    outerRadius={68}
                    paddingAngle={4}
                    stroke="none"
                    isAnimationActive={false}
                  >
                    {chartData.map((entry) => (
                      <Cell key={entry.name} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>

              <div className="chart-center">
                <strong>
                  {compliantShare == null ? '—' : `${Number(compliantShare.toFixed(1))}%`}
                </strong>
                <span>Compliant</span>
              </div>
            </>
          ) : (
            <div className="chart-empty">No audit data</div>
          )}
        </div>

        <div className="compliance-legend">
          <div>
            <span className="legend-dot green-dot" />
            <span>Compliant</span>
            <strong>{summary?.status_counts.compliant ?? '—'}</strong>
          </div>
          <div>
            <span className="legend-dot amber-dot" />
            <span>Drift</span>
            <strong>{summary?.status_counts.drift ?? '—'}</strong>
          </div>
          <div>
            <span className="legend-dot red-dot" />
            <span>Invalid</span>
            <strong>{summary?.status_counts.invalid ?? '—'}</strong>
          </div>
          <div className="legend-total">
            <span>Total audits</span>
            <strong>{summary?.total_audits ?? '—'}</strong>
          </div>
        </div>
      </div>

      <div className="compliance-footer">
        <ShieldCheck size={15} />
        Average configuration match: {averageScore == null ? '—' : `${averageScore.toFixed(2)}%`}
      </div>
    </section>
  )
}
