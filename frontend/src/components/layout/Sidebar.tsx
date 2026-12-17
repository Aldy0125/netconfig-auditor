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
import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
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
  onNavigate?: (path: string) => void
}) {
  const [tooltip, setTooltip] = useState<{ label: string; top: number } | null>(null)
  const tooltipTimer = useRef<number | undefined>(undefined)

  function cancelDismiss() {
    window.clearTimeout(tooltipTimer.current)
  }
  function hideLater() {
    cancelDismiss()
    tooltipTimer.current = window.setTimeout(() => {
      if (!document.activeElement?.matches('.compact .sidebar-link:focus-visible')) {
        setTooltip(null)
      }
    }, 180)
  }

  useEffect(() => {
    const dismiss = () => setTooltip(null)
    window.addEventListener('resize', dismiss)
    window.addEventListener('scroll', dismiss, true)
    return () => {
      window.clearTimeout(tooltipTimer.current)
      window.removeEventListener('resize', dismiss)
      window.removeEventListener('scroll', dismiss, true)
    }
  }, [])

  function reveal(element: HTMLElement, label: string) {
    if (!compact) return
    cancelDismiss()
    setTooltip({ label, top: Math.max(8, Math.min(element.getBoundingClientRect().top, window.innerHeight - 100)) })
  }

  function renderLink({ label, path, icon: Icon, comingSoon }: Destination) {
    const accessibleLabel = comingSoon ? `${label}, coming soon` : label
    return (
      <NavLink
        key={path}
        to={path}
        end={path === '/'}
        onClick={() => { setTooltip(null); onNavigate?.(path) }}
        aria-label={accessibleLabel}
        onMouseEnter={event => reveal(event.currentTarget, accessibleLabel)}
        onMouseLeave={hideLater}
        onFocus={event => reveal(event.currentTarget, accessibleLabel)}
        onBlur={() => setTooltip(null)}
        onKeyDown={event => { if (event.key === 'Escape') setTooltip(null) }}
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
      </div>
      {compact && tooltip && createPortal(
        <div className="rail-tooltip" aria-hidden="true" style={{ top: tooltip.top }} onMouseEnter={cancelDismiss} onMouseLeave={hideLater}>{tooltip.label}</div>,
        document.body,
      )}
    </div>
  )
}
