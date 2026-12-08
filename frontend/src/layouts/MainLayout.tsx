import { useState } from 'react'
import { Outlet } from 'react-router-dom'
import Sidebar from '../components/layout/Sidebar'
import Topbar from '../components/layout/Topbar'

export default function MainLayout() {
  const [isMobileNavOpen, setIsMobileNavOpen] = useState(false)

  const closeMobileNavigation = () => {
    setIsMobileNavOpen(false)
  }

  const toggleMobileNavigation = () => {
    setIsMobileNavOpen((isOpen) => !isOpen)
  }

  return (
    <div className="app-shell">
      {isMobileNavOpen && (
        <button
          type="button"
          className="mobile-nav-overlay"
          aria-label="Close navigation menu"
          onClick={closeMobileNavigation}
        />
      )}

      <Sidebar
        isMobileOpen={isMobileNavOpen}
        onClose={closeMobileNavigation}
      />

      <div className="app-main">
        <Topbar
          isMobileNavOpen={isMobileNavOpen}
          onMenuClick={toggleMobileNavigation}
        />

        <main className="page-container">
          <Outlet />
        </main>

        <footer className="app-footer">
          <span>NETCONFIG AUDITOR</span>
          <span>Network Automation & Infrastructure as Code</span>
        </footer>
      </div>
    </div>
  )
}
