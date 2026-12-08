import { useEffect, useState } from 'react'
import {
  Activity,
  ArrowUpRight,
  Boxes,
  CircleAlert,
  Clock3,
  GitBranch,
  Layers3,
  RefreshCw,
  Router,
  ShieldCheck,
} from 'lucide-react'
import { Link } from 'react-router-dom'

import MetricCards from '../../components/dashboard/MetricCards'
import ComplianceSummary from '../../components/dashboard/ComplianceSummary'
import NetworkTopology from '../../components/dashboard/NetworkTopology'
import RecentAuditResults from '../../components/dashboard/RecentAuditResults'

import {
  getAudits,
  getBackups,
  getDashboardSummary,
  getDevices,
} from '../../services/api'

import type {
  AuditListResponse,
  BackupListResponse,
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
  const [backups, setBackups] = useState<BackupListResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [errors, setErrors] = useState<string[]>([])

  useEffect(() => {
    let active = true

    async function loadDashboard() {
      const results = await Promise.allSettled([
        getDashboardSummary(),
        getAudits(5, 0),
        getDevices(),
        getBackups(5, 0),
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

      if (results[3].status === 'fulfilled') {
        setBackups(results[3].value)
      } else {
        failures.push(`Backup history: ${errorMessage(results[3].reason)}`)
      }

      setErrors(failures)
      setLoading(false)
    }

    loadDashboard()

    return () => {
      active = false
    }
  }, [])

  const recentBackups = backups?.items ?? []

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

      <MetricCards summary={summary} loading={loading} />

      <div className="dashboard-grid topology-grid">
        <NetworkTopology devices={devices} />


        <ComplianceSummary summary={summary} />
      </div>

      <div className="dashboard-grid detail-grid">
        <RecentAuditResults
          audits={audits?.items ?? []}
          loading={loading}
          formatDate={formatDate}
        />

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

      <section className="panel backup-panel">
        <div className="panel-heading">
          <div className="panel-title">
            <div className="panel-icon cyan">
              <Layers3 size={19} />
            </div>
            <div>
              <h2>Backup Summary</h2>
              <p>Latest configuration backups and integrity verification</p>
            </div>
          </div>
          <Link to="/backup" className="panel-link">
            View all <ArrowUpRight size={15} />
          </Link>
        </div>

        <div className="topology-summary">
          <div>
            <strong>{backups?.total ?? '-'}</strong>
            <span>Total backups</span>
          </div>
          <div>
            <strong>{recentBackups[0]?.device ?? '-'}</strong>
            <span>Latest device</span>
          </div>
          <div>
            <strong>{recentBackups[0]?.integrity_status ?? '-'}</strong>
            <span>Latest integrity</span>
          </div>
          <div>
            <strong>{formatDate(recentBackups[0]?.created_at)}</strong>
            <span>Latest backup</span>
          </div>
        </div>

        <div className="table-scroll">
          <table className="audit-table">
            <thead>
              <tr>
                <th>Device</th>
                <th>Backup ID</th>
                <th>Type</th>
                <th>Files</th>
                <th>Size (bytes)</th>
                <th>Integrity</th>
                <th>Created</th>
              </tr>
            </thead>
            <tbody>
              {recentBackups.map((backup) => (
                <tr key={`${backup.device}-${backup.backup_id}`}>
                  <td><strong>{backup.device}</strong></td>
                  <td className="mono-text">{backup.backup_id}</td>
                  <td>{backup.backup_type ?? 'Not available'}</td>
                  <td>{backup.file_count ?? '-'}</td>
                  <td>
                    {backup.total_size_bytes?.toLocaleString('id-ID') ?? '-'}
                  </td>
                  <td>
                    <span
                      className={`status-pill ${
                        backup.integrity_status === 'verified'
                          ? 'status-compliant'
                          : 'status-invalid'
                      }`}
                    >
                      {backup.integrity_status}
                    </span>
                  </td>
                  <td>{formatDate(backup.created_at)}</td>
                </tr>
              ))}

              {!loading && backups && recentBackups.length === 0 && (
                <tr>
                  <td colSpan={7} className="empty-cell">
                    No backup records available.
                  </td>
                </tr>
              )}

              {!loading && !backups && (
                <tr>
                  <td colSpan={7} className="empty-cell">
                    Backup data could not be loaded.
                  </td>
                </tr>
              )}

              {loading && (
                <tr>
                  <td colSpan={7} className="empty-cell">
                    Loading backup records...
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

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
