import {
  ArrowDownRight,
  CheckCircle2,
  FileText,
  Router,
} from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import type { DashboardSummary } from '../../types/api'

type MetricProps = {
  label: string
  value: string | number
  description: string
  icon: LucideIcon
  tone: 'blue' | 'green' | 'amber' | 'cyan'
}

function MetricCard({
  label,
  value,
  description,
  icon: Icon,
  tone,
}: MetricProps) {
  return (
    <section className="metric-card">
      <div className="metric-top">
        <span>{label}</span>
        <div className={`metric-icon ${tone}`}>
          <Icon size={19} />
        </div>
      </div>
      <div className="metric-value">{value}</div>
      <div className="metric-description">{description}</div>
    </section>
  )
}

type MetricCardsProps = {
  summary: DashboardSummary | null
  loading: boolean
}

export default function MetricCards({
  summary,
  loading,
}: MetricCardsProps) {
  const hasCounts = summary?.report_files != null && summary.evidence_sources != null
  return (
    <div className="metric-grid">
      <MetricCard
        label={hasCounts ? 'Audit Runs' : 'Total Audits'}
        value={loading ? '—' : summary?.total_audits ?? '—'}
        description={hasCounts
          ? `${summary.report_files} report files · ${summary.evidence_sources} evidence paths`
          : 'Historical audit reports'}
        icon={FileText}
        tone="blue"
      />

      <MetricCard
        label="Compliant"
        value={loading ? '—' : summary?.status_counts.compliant ?? '—'}
        description="Configurations matching baseline"
        icon={CheckCircle2}
        tone="green"
      />

      <MetricCard
        label="Drift Detected"
        value={loading ? '—' : summary?.status_counts.drift ?? '—'}
        description="Configurations with differences"
        icon={ArrowDownRight}
        tone="amber"
      />

      <MetricCard
        label="Devices with History"
        value={loading ? '—' : summary?.devices_with_history ?? '—'}
        description="Devices recorded in audit history"
        icon={Router}
        tone="cyan"
      />
    </div>
  )
}
