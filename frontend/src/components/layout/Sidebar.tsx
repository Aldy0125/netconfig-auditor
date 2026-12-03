import {
  Activity,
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

const navigation: {
  label: string
  path: string
  icon: LucideIcon
}[] = [
  { label: 'Overview', path: '/', icon: LayoutDashboard },
  { label: 'Infrastructure as Code', path: '/infrastructure', icon: Blocks },
  { label: 'Configuration Automation', path: '/automation', icon: Workflow },
  { label: 'Validation & Audit', path: '/audit', icon: ScanSearch },
  { label: 'Backup & Restoration', path: '/backup', icon: DatabaseBackup },
  { label: 'Automated Testing', path: '/testing', icon: FlaskConical },
  { label: 'Version Control', path: '/version-control', icon: GitBranch },
]

export default function Sidebar() {
  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <div className="brand-icon">
          <Network size={25} />
        </div>
        <div>
          <div className="brand-name">NetConfig</div>
          <div className="brand-subtitle">AUDITOR PLATFORM</div>
        </div>
      </div>

      <div className="sidebar-section-label">MAIN WORKSPACE</div>

      <nav className="sidebar-nav">
        {navigation.map(({ label, path, icon: Icon }) => (
          <NavLink
            key={path}
            to={path}
            end={path === '/'}
            className={({ isActive }) =>
              `sidebar-link ${isActive ? 'active' : ''}`
            }
          >
            <Icon size={19} strokeWidth={1.8} />
            <span>{label}</span>
            {path === '/' && <span className="nav-indicator" />}
          </NavLink>
        ))}
      </nav>

      <div className="sidebar-bottom">
        <div className="sidebar-lab-card">
          <div className="lab-card-icon">
            <Activity size={18} />
          </div>
          <div>
            <strong>Network Lab</strong>
            <span>3 routers · 2 hosts declared</span>
          </div>
        </div>

        <div className="sidebar-footer">
          <div className="avatar">PT</div>
          <div className="profile-info">
            <strong>Project Team</strong>
            <span>Multi-role workspace</span>
          </div>
        </div>
      </div>
    </aside>
  )
}
