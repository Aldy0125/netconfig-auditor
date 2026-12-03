import { ChevronRight, CircleHelp, Bell } from 'lucide-react'
import { useLocation } from 'react-router-dom'

const titles: Record<string, string> = {
  '/': 'Project Overview',
  '/infrastructure': 'Infrastructure as Code',
  '/automation': 'Configuration Automation',
  '/audit': 'Validation & Audit',
  '/backup': 'Backup & Restoration',
  '/testing': 'Automated Testing',
  '/version-control': 'Version Control',
}

export default function Topbar() {
  const location = useLocation()
  const title = titles[location.pathname] ?? 'Workspace'

  return (
    <header className="topbar">
      <div className="breadcrumb">
        <span>PROJECT 4</span>
        <ChevronRight size={15} />
        <strong>{title}</strong>
      </div>

      <div className="topbar-actions">
        <span className="environment-label">
          <span className="environment-dot" />
          Development Environment
        </span>
        <button className="icon-button" aria-label="Help">
          <CircleHelp size={19} />
        </button>
        <button className="icon-button" aria-label="Notifications">
          <Bell size={19} />
        </button>
        <div className="topbar-avatar">PT</div>
      </div>
    </header>
  )
}
