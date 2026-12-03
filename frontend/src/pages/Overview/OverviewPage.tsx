import { useEffect, useMemo, useState } from 'react'
import {
  Activity,
  ArrowDownRight,
  ArrowUpRight,
  Boxes,
  CheckCircle2,
  CircleAlert,
  Clock3,
  FileText,
  GitBranch,
  Layers3,
  Link2,
  Monitor,
  Network,
  RefreshCw,
  Router,
  ShieldCheck,
  XCircle,
} from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import {
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
} from 'recharts'
import { Link } from 'react-router-dom'

import {
  getAudits,
  getDashboardSummary,
  getDevices,
} from '../../services/api'

import type {
  AuditListResponse,
  DashboardSummary,
  DeviceListResponse,
} from '../../types/api'

function formatDate(value: string | null | undefined) {
  if (!value) return 'Not available'

  const date = new Date(value)

  if (Number.isNaN(date.getTime())) return value

  return new Intl.DateTimeFormat('id-ID', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date)
}

function errorMessage(error: unknown) {
  return error instanceof Error ? error.message : 'Unknown API error'
}

type MetricProps = {
  label: string
  value: string | number
  description: string
  icon: LucideIcon
  tone: string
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

const topologyNodes = [
  { name: 'H1', kind: 'host', segment: 'LAN 1' },
  { name: 'R1', kind: 'router', segment: '10.10.12.0/30' },
  { name: 'R2', kind: 'router', segment: 'Core Router' },
  { name: 'R3', kind: 'router', segment: '10.10.23.0/30' },
  { name: 'H2', kind: 'host', segment: 'LAN 2' },
] as const

const workspaces = [
  {
    title: 'Infrastructure as Code',
    description: 'Topology, device inventory, Ansible inventory and templates.',
    path: '/infrastructure',
    icon: Boxes,
  },
  {
    title: 'Configuration Automation',
    description: 'Playbooks, automation jobs and approval workflow.',
    path: '/automation',
    icon: RefreshCw,
  },
  {
    title: 'Validation & Audit',
    description: 'Compliance checking, drift detection and configuration diff.',
    path: '/audit',
    icon: ShieldCheck,
  },
  {
    title: 'Backup & Restoration',
    description: 'Configuration backup, restore and recovery verification.',
    path: '/backup',
    icon: Layers3,
  },
  {
    title: 'Automated Testing',
    description: 'Consistency, performance and failure recovery experiments.',
    path: '/testing',
    icon: Activity,
  },
  {
    title: 'Version Control',
    description: 'Repository, commit history and configuration changes.',
    path: '/version-control',
    icon: GitBranch,
  },
]

export default function OverviewPage() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null)
  const [audits, setAudits] = useState<AuditListResponse | null>(null)
  const [devices, setDevices] = useState<DeviceListResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [errors, setErrors] = useState<string[]>([])

  useEffect(() => {
    let active = true

    async function loadDashboard() {
      const results = await Promise.allSettled([
        getDashboardSummary(),
        getAudits(5, 0),
        getDevices(),
      ])

      if (!active) return

      const failures: string[] = []

      if (results[0].status === 'fulfilled') {
        setSummary(results[0].value)
      } else {
        failures.push(`Dashboard summary: ${errorMessage(results[0].reason)}`)
      }

      if (results[1].status === 'fulfilled') {
        setAudits(results[1].value)
      } else {
        failures.push(`Audit history: ${errorMessage(results[1].reason)}`)
      }

      if (results[2].status === 'fulfilled') {
        setDevices(results[2].value)
      } else {
        failures.push(`Device inventory: ${errorMessage(results[2].reason)}`)
      }

      setErrors(failures)
      setLoading(false)
    }

    loadDashboard()

    return () => {
      active = false
    }
  }, [])

  const deviceMap = useMemo(
    () => new Map((devices?.items ?? []).map((device) => [device.name, device])),
    [devices],
  )

  const chartData = summary
    ? [
        { name: 'Compliant', value: summary.status_counts.compliant, color: '#15966a' },
        { name: 'Drift', value: summary.status_counts.drift, color: '#e5a33a' },
        { name: 'Invalid', value: summary.status_counts.invalid, color: '#df5c62' },
      ].filter((item) => item.value > 0)
    : []

  const compliance = summary?.average_compliance_score_percent
  const recentAudits = audits?.items ?? []

  return (
    <div className="overview-page">
      <div className="page-heading">
        <div>
          <div className="eyebrow">NETWORK AUTOMATION & INFRASTRUCTURE AS CODE</div>
          <h1>Project Overview</h1>
          <p>
            Central workspace for network configuration, automation and
            infrastructure validation.
          </p>
        </div>

        <div className="overview-date">
          <Clock3 size={16} />
          <span>Latest audit: {formatDate(summary?.latest_audit_at)}</span>
        </div>
      </div>

      {errors.length > 0 && (
        <div className="api-warning">
          <CircleAlert size={18} />
          <div>
            <strong>Some dashboard data could not be loaded.</strong>
            {errors.map((error) => (
              <div key={error}>{error}</div>
            ))}
            <span>Check that FastAPI is running on port 8000.</span>
          </div>
        </div>
      )}

      <div className="metric-grid">
        <MetricCard
          label="Total Audits"
          value={loading ? '—' : summary?.total_audits ?? '—'}
          description="Historical audit reports"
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

      <div className="dashboard-grid topology-grid">
        <section className="panel topology-panel">
          <div className="panel-heading">
            <div className="panel-title">
              <div className="panel-icon blue">
                <Network size={19} />
              </div>
              <div>
                <h2>Network Topology</h2>
                <p>Declared Containerlab topology · 3 routers · 2 hosts</p>
              </div>
            </div>
            <span className="neutral-badge">DESIGN VIEW</span>
          </div>

          <div className="topology-summary">
            <div><Router size={16} /><strong>3</strong><span>Routers</span></div>
            <div><Monitor size={16} /><strong>2</strong><span>Hosts</span></div>
            <div><Link2 size={16} /><strong>4</strong><span>Links</span></div>
            <div><Boxes size={16} /><strong>5</strong><span>Nodes</span></div>
          </div>

          <div className="topology-stage">
            <div className="topology-stage-label">H1 — R1 — R2 — R3 — H2</div>
            <div className="topology-flow">
              {topologyNodes.map((node, index) => {
                const device = deviceMap.get(node.name)
                const state =
                  node.kind === 'host'
                    ? 'Defined host'
                    : device?.connection_status === 'unknown'
                      ? 'State unknown'
                      : device?.connection_status ?? 'Not returned'

                const NodeIcon = node.kind === 'host' ? Monitor : Router

                return (
                  <div className="topology-segment" key={node.name}>
                    <div className={`topology-node ${node.kind}`}>
                      <div className="topology-node-icon">
                        <NodeIcon size={25} />
                      </div>
                      <strong>{node.name}</strong>
                      <span>{node.kind === 'host' ? 'Host' : 'FRR Router'}</span>
                      <small>{state}</small>
                    </div>
                    {index < topologyNodes.length - 1 && (
                      <div className="topology-connector">
                        <span />
                        <i />
                      </div>
                    )}
                  </div>
                )
              })}
            </div>
          </div>

          <div className="topology-note">
            <CircleAlert size={16} />
            <span>
              This is the declared topology. Live interface and OSPF adjacency
              status have not yet been verified by the API.
            </span>
          </div>
        </section>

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
                    <strong>{compliance == null ? '—' : `${compliance.toFixed(1)}%`}</strong>
                    <span>Compliance</span>
                  </div>
                </>
              ) : (
                <div className="chart-empty">No audit data</div>
              )}
            </div>

            <div className="compliance-legend">
              <div><span className="legend-dot green-dot" /> <span>Compliant</span><strong>{summary?.status_counts.compliant ?? '—'}</strong></div>
              <div><span className="legend-dot amber-dot" /> <span>Drift</span><strong>{summary?.status_counts.drift ?? '—'}</strong></div>
              <div><span className="legend-dot red-dot" /> <span>Invalid</span><strong>{summary?.status_counts.invalid ?? '—'}</strong></div>
              <div className="legend-total"><span>Total audits</span><strong>{summary?.total_audits ?? '—'}</strong></div>
            </div>
          </div>

          <div className="compliance-footer">
            <ShieldCheck size={15} />
            Average score from historical audit reports
          </div>
        </section>
      </div>

      <div className="dashboard-grid detail-grid">
        <section className="panel audit-panel">
          <div className="panel-heading">
            <div className="panel-title">
              <div className="panel-icon blue">
                <FileText size={19} />
              </div>
              <div>
                <h2>Recent Audit Results</h2>
                <p>Latest recorded configuration audits</p>
              </div>
            </div>
            <Link to="/audit" className="panel-link">
              View all <ArrowUpRight size={15} />
            </Link>
          </div>

          <div className="table-scroll">
            <table className="audit-table">
              <thead>
                <tr>
                  <th>Device</th>
                  <th>Run ID</th>
                  <th>Result</th>
                  <th>Changes</th>
                  <th>Generated</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {recentAudits.map((audit) => (
                  <tr key={`${audit.device}-${audit.run_id}-${audit.report_path}`}>
                    <td><strong>{audit.device}</strong></td>
                    <td className="mono-text">{audit.run_id}</td>
                    <td>
                      <span className={`status-pill status-${audit.status}`}>
                        {audit.status === 'compliant' && <CheckCircle2 size={13} />}
                        {audit.status === 'drift' && <CircleAlert size={13} />}
                        {audit.status === 'invalid' && <XCircle size={13} />}
                        {audit.status}
                      </span>
                    </td>
                    <td>{audit.total_changes}</td>
                    <td>{formatDate(audit.generated_at)}</td>
                    <td>
                      <Link
                        className="table-link"
                        to={`/audit?device=${encodeURIComponent(audit.device)}&run_id=${encodeURIComponent(audit.run_id)}`}
                      >
                        View
                      </Link>
                    </td>
                  </tr>
                ))}
                {!loading && recentAudits.length === 0 && (
                  <tr><td colSpan={6} className="empty-cell">No audit records available.</td></tr>
                )}
                {loading && (
                  <tr><td colSpan={6} className="empty-cell">Loading audit records...</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </section>

        <section className="panel devices-panel">
          <div className="panel-heading">
            <div className="panel-title">
              <div className="panel-icon cyan">
                <Router size={19} />
              </div>
              <div>
                <h2>Device Inventory</h2>
                <p>Registered FRR routers</p>
              </div>
            </div>
            <Link to="/infrastructure" className="panel-link">
              View all <ArrowUpRight size={15} />
            </Link>
          </div>

          <div className="device-list">
            {(devices?.items ?? []).map((device) => (
              <div className="device-row" key={device.name}>
                <div className="device-avatar"><Router size={18} /></div>
                <div className="device-info">
                  <strong>{device.name}</strong>
                  <span>{device.management_ip}</span>
                </div>
                <span className="unknown-status">{device.connection_status}</span>
              </div>
            ))}
            {!loading && devices?.items.length === 0 && (
              <div className="empty-cell">No registered devices.</div>
            )}
            {loading && <div className="empty-cell">Loading devices...</div>}
          </div>

          <div className="device-footnote">
            <CircleAlert size={14} />
            Connection state is not yet provided by a live network agent.
          </div>
        </section>
      </div>

      <section className="workspace-section">
        <div className="section-heading">
          <div>
            <div className="eyebrow">PROJECT 4 SCOPE</div>
            <h2>Project Workspaces</h2>
            <p>Access the six official Network Automation project workstreams.</p>
          </div>
        </div>

        <div className="workspace-grid">
          {workspaces.map(({ title, description, path, icon: Icon }) => (
            <Link to={path} className="workspace-card" key={path}>
              <div className="workspace-card-icon"><Icon size={20} /></div>
              <div className="workspace-card-content">
                <strong>{title}</strong>
                <span>{description}</span>
              </div>
              <ArrowUpRight size={17} className="workspace-arrow" />
            </Link>
          ))}
        </div>
      </section>
    </div>
  )
}
