import {
  Blocks,
  DatabaseBackup,
  FlaskConical,
  GitBranch,
  LayoutDashboard,
  Network,
  ScanSearch,
  Workflow,
} from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { NavLink } from 'react-router-dom'

type Destination = {
  label: string
  path: string
  icon: LucideIcon
  comingSoon?: boolean
}

const overview: Destination = { label: 'Overview', path: '/', icon: LayoutDashboard }

const groups: { label: string; items: Destination[] }[] = [
  {
    label: 'Plan & change',
    items: [
      { label: 'Infrastructure as Code', path: '/infrastructure', icon: Blocks, comingSoon: true },
      { label: 'Configuration Automation', path: '/automation', icon: Workflow, comingSoon: true },
    ],
  },
  {
    label: 'Verify & recover',
    items: [
      { label: 'Validation & Audit', path: '/audit', icon: ScanSearch, comingSoon: true },
      { label: 'Backup & Restoration', path: '/backup', icon: DatabaseBackup, comingSoon: true },
      { label: 'Automated Testing', path: '/testing', icon: FlaskConical },
    ],
  },
  {
    label: 'Trace changes',
    items: [{ label: 'Version Control', path: '/version-control', icon: GitBranch, comingSoon: true }],
  },
]

const isPublicMode = import.meta.env.VITE_APP_MODE !== 'private'

export default function Sidebar({
  compact = false,
  onNavigate,
}: {
  compact?: boolean
  onNavigate?: () => void
}) {
  function renderLink({ label, path, icon: Icon, comingSoon }: Destination) {
    return (
      <NavLink
        key={path}
        to={path}
        end={path === '/'}
        onClick={onNavigate}
        aria-label={comingSoon ? `${label}, coming soon` : label}
        title={compact ? (comingSoon ? `${label} (Coming soon)` : label) : undefined}
        className={({ isActive }) => `sidebar-link${isActive ? ' active' : ''}`}
      >
        <Icon size={20} strokeWidth={1.75} aria-hidden="true" />
        <span className="nav-text">
          {label}
          {comingSoon && <small>Coming soon</small>}
        </span>
      </NavLink>
    )
  }

  return (
    <div className={`sidebar-content${compact ? ' compact' : ''}`}>
      <div className="sidebar-brand">
        <Network size={28} strokeWidth={1.8} className="brand-mark" aria-hidden="true" />
        <div className="brand-text">
          <strong>NetConfig Auditor</strong>
          <span>Network Automation & IaC</span>
        </div>
      </div>
      <nav aria-label="Main navigation" className="sidebar-nav">
        {renderLink(overview)}
        {!isPublicMode && groups.map((group) => (
          <div className="nav-group" key={group.label}>
            <span className="nav-group-label">{group.label}</span>
            {group.items.map(renderLink)}
          </div>
        ))}
      </nav>
      <div className="sidebar-bottom">
        <span className="sidebar-mode">{isPublicMode ? 'Public overview' : 'Private workspace'}</span>
        <span className="sidebar-context">Project 4 · Network lab</span>
      </div>
    </div>
  )
}
