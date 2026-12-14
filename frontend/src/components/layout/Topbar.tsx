import { ChevronRight, CircleHelp, Bell, Menu } from 'lucide-react'
import { useLocation } from 'react-router-dom'

type TopbarProps = {
  isMobileNavOpen: boolean
  onMenuClick: () => void
}

const titles: Record<string, string> = {
  '/': 'Project Overview',
  '/infrastructure': 'Infrastructure as Code',
  '/automation': 'Configuration Automation',
  '/audit': 'Validation & Audit',
  '/backup': 'Backup & Restoration',
  '/testing': 'Automated Testing',
  '/version-control': 'Version Control',
}

export default function Topbar({
  isMobileNavOpen,
  onMenuClick,
}: TopbarProps) {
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
          {import.meta.env.DEV
            ? 'Development Environment'
            : import.meta.env.VITE_VERCEL_ENV === 'production'
              ? 'Production Environment'
              : import.meta.env.VITE_VERCEL_ENV === 'preview'
                ? 'Preview Environment'
                : 'Production Build'}
        </span>

        <button className="icon-button" aria-label="Help">
          <CircleHelp size={19} />
        </button>

        <button className="icon-button" aria-label="Notifications">
          <Bell size={19} />
        </button>

        <div className="topbar-avatar">PT</div>

        <button
          type="button"
          className="mobile-menu-button"
          aria-label={
            isMobileNavOpen
              ? 'Close navigation menu'
              : 'Open navigation menu'
          }
          aria-expanded={isMobileNavOpen}
          aria-controls="main-navigation"
          onClick={onMenuClick}
        >
          <Menu size={21} />
        </button>
      </div>
    </header>
  )
}
