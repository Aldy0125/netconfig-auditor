import { Menu, Moon, PanelLeftClose, PanelLeftOpen, Sun } from 'lucide-react'
import { useLocation } from 'react-router-dom'

export type Theme = 'light' | 'dark'

const titles: Record<string, string> = {
  '/': 'Project Overview',
  '/infrastructure': 'Infrastructure as Code',
  '/automation': 'Configuration Automation',
  '/audit': 'Validation & Audit',
  '/backup': 'Backup & Restoration',
  '/testing': 'Automated Testing',
  '/version-control': 'Version Control',
}

type TopbarProps = {
  theme: Theme
  onToggleTheme: () => void
  isCompact: boolean
  onToggleSidebar: () => void
  isMobileNavOpen: boolean
  onMenuClick: () => void
}

export default function Topbar({
  theme,
  onToggleTheme,
  isCompact,
  onToggleSidebar,
  isMobileNavOpen,
  onMenuClick,
}: TopbarProps) {
  const title = titles[useLocation().pathname] ?? 'Workspace'
  const targetTheme = theme === 'light' ? 'dark' : 'light'
  const ThemeIcon = theme === 'light' ? Moon : Sun
  const SidebarIcon = isCompact ? PanelLeftOpen : PanelLeftClose

  return (
    <header className="topbar">
      <div className="topbar-start">
        <button
          type="button"
          className="icon-button mobile-menu-button"
          id="mobile-menu-trigger"
          aria-label="Open navigation menu"
          aria-expanded={isMobileNavOpen}
          aria-controls="mobile-navigation"
          onClick={onMenuClick}
        >
          <Menu size={21} aria-hidden="true" />
        </button>
        <button
          type="button"
          className="icon-button desktop-menu-button"
          id="desktop-menu-trigger"
          aria-label={isCompact ? 'Expand sidebar' : 'Collapse sidebar'}
          aria-expanded={!isCompact}
          aria-controls="desktop-navigation"
          onClick={onToggleSidebar}
        >
          <SidebarIcon size={20} aria-hidden="true" />
        </button>
        <div className="breadcrumb">
          <span className="topbar-brand">NetConfig Auditor</span>
          <strong>{title}</strong>
        </div>
      </div>
      <button
        type="button"
        className="theme-toggle"
        aria-label={`Switch to ${targetTheme} mode`}
        onClick={onToggleTheme}
      >
        <ThemeIcon size={19} aria-hidden="true" />
        <span>{targetTheme === 'dark' ? 'Dark' : 'Light'}</span>
      </button>
    </header>
  )
}
