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
  ShieldCheck,
} from 'lucide-react'
import { Link } from 'react-router-dom'

import NetworkPerformance from '../../components/dashboard/NetworkPerformance'
import MetricCards from '../../components/dashboard/MetricCards'
import ComplianceSummary from '../../components/dashboard/ComplianceSummary'
import NetworkTopology from '../../components/dashboard/NetworkTopology'

import {
  getPublicDashboardSummary,
  getPublicExperiment,
} from '../../services/api'

import type {
  DashboardSummary,
  PublicExperimentResponse,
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

const isPublicMode = import.meta.env.VITE_APP_MODE !== 'private'

export default function OverviewPage() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null)
  const [experiment, setExperiment] = useState<PublicExperimentResponse | null>(null)
  const [experimentError, setExperimentError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [errors, setErrors] = useState<string[]>([])

  useEffect(() => {
    let active = true

    async function loadDashboard() {
      const results = await Promise.allSettled([
        getPublicDashboardSummary(),
        getPublicExperiment(),
      ])

      if (!active) return

      const failures: string[] = []

      if (results[0].status === 'fulfilled') {
        setSummary(results[0].value)
      } else {
        failures.push(`Dashboard summary: ${errorMessage(results[0].reason)}`)
      }

      if (results[1].status === 'fulfilled') {
        setExperiment(results[1].value)
      } else {
        setExperimentError(errorMessage(results[1].reason))
      }

      setErrors(failures)
      setLoading(false)
    }

    loadDashboard()

    return () => {
      active = false
    }
  }, [])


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
        <NetworkTopology devices={null} />


        <ComplianceSummary summary={summary} />
      </div>

      <NetworkPerformance
        data={experiment}
        loading={loading}
        error={experimentError}
      />

      {!isPublicMode && (
        <>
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
        </>
      )}
    </div>
  )
}
