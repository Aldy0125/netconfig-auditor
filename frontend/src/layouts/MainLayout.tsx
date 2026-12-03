import { Outlet } from 'react-router-dom'
import Sidebar from '../components/layout/Sidebar'
import Topbar from '../components/layout/Topbar'

export default function MainLayout() {
  return (
    <div className="app-shell">
      <Sidebar />

      <div className="app-main">
        <Topbar />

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
