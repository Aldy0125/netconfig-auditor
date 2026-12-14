import { useEffect, useRef, useState } from 'react'
import { Outlet, useLocation } from 'react-router-dom'
import { X } from 'lucide-react'
import Sidebar from '../components/layout/Sidebar'
import Topbar from '../components/layout/Topbar'
import type { Theme } from '../components/layout/Topbar'

const preferenceKey = 'netconfig-theme'
const drawerQuery = '(max-width: 767px), (hover: none)'

function readPreference(): Theme | null {
  try {
    const saved = localStorage.getItem(preferenceKey)
    return saved === 'light' || saved === 'dark' ? saved : null
  } catch {
    return null
  }
}

function systemTheme(): Theme {
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

export default function MainLayout() {
  const [theme, setTheme] = useState<Theme>(() => readPreference() ?? systemTheme())
  const explicitTheme = useRef(readPreference() !== null)
  const [isCompact, setIsCompact] = useState(() => window.matchMedia('(max-width: 1100px)').matches)
  const explicitCompact = useRef(false)
  const [isMobileNavOpen, setIsMobileNavOpen] = useState(false)
  const drawerRef = useRef<HTMLDialogElement>(null)
  const location = useLocation()
  const previousPath = useRef(location.pathname)
  const drawerNavigation = useRef(false)

  useEffect(() => {
    const media = window.matchMedia('(max-width: 1100px)')
    function onChange(event: MediaQueryListEvent) {
      if (!explicitCompact.current) setIsCompact(event.matches)
    }
    media.addEventListener('change', onChange)
    return () => media.removeEventListener('change', onChange)
  }, [])

  useEffect(() => {
    document.documentElement.dataset.theme = theme
  }, [theme])

  useEffect(() => {
    const media = window.matchMedia('(prefers-color-scheme: dark)')
    function onChange(event: MediaQueryListEvent) {
      if (!explicitTheme.current) setTheme(event.matches ? 'dark' : 'light')
    }
    media.addEventListener('change', onChange)
    return () => media.removeEventListener('change', onChange)
  }, [])

  useEffect(() => {
    const drawer = window.matchMedia(drawerQuery)
    function closeOnDesktop(event: MediaQueryListEvent) {
      if (!event.matches && drawerRef.current?.open) drawerRef.current.close()
    }
    drawer.addEventListener('change', closeOnDesktop)
    return () => drawer.removeEventListener('change', closeOnDesktop)
  }, [])

  useEffect(() => {
    const title = document.querySelector('main h1')?.textContent
    document.title = title ? `${title} | NetConfig Auditor` : 'NetConfig Auditor'
    if (previousPath.current !== location.pathname) {
      previousPath.current = location.pathname
      window.scrollTo(0, 0)
      document.getElementById('main-content')?.focus({ preventScroll: true })
    }
  }, [location.pathname])

  function toggleTheme() {
    const next = theme === 'light' ? 'dark' : 'light'
    explicitTheme.current = true
    document.documentElement.dataset.theme = next
    setTheme(next)
    try {
      localStorage.setItem(preferenceKey, next)
    } catch {
      // The theme still works when browser storage is unavailable.
    }
  }

  function openDrawer() {
    if (!drawerRef.current?.open) {
      drawerRef.current?.showModal()
      setIsMobileNavOpen(true)
    }
  }

  function closeDrawer() {
    drawerRef.current?.close()
  }

  function onDrawerClosed() {
    setIsMobileNavOpen(false)
    if (!drawerNavigation.current) {
      const trigger = window.matchMedia(drawerQuery).matches
        ? 'mobile-menu-trigger'
        : 'desktop-menu-trigger'
      document.getElementById(trigger)?.focus()
    } else {
      document.getElementById('main-content')?.focus({ preventScroll: true })
    }
    drawerNavigation.current = false
  }

  return (
    <div className={`app-shell${isCompact ? ' rail-compact' : ''}`}>
      <a className="skip-link" href="#main-content">Skip to content</a>
      <aside className="desktop-sidebar" id="desktop-navigation">
        <Sidebar compact={isCompact} />
      </aside>
      <dialog
        ref={drawerRef}
        id="mobile-navigation"
        className="mobile-drawer"
        aria-label="Navigation menu"
        onClose={onDrawerClosed}
        onClick={(event) => { if (event.target === event.currentTarget) closeDrawer() }}
      >
        <div className="drawer-inner">
          <div className="drawer-header">
            <span>Navigation</span>
            <button type="button" className="icon-button" onClick={closeDrawer} aria-label="Close navigation menu" autoFocus>
              <X size={21} aria-hidden="true" />
            </button>
          </div>
          <Sidebar onNavigate={path => {
            drawerNavigation.current = path !== location.pathname
            closeDrawer()
          }} />
        </div>
      </dialog>

      <div className="app-main">
        <Topbar
          theme={theme}
          onToggleTheme={toggleTheme}
          isCompact={isCompact}
          onToggleSidebar={() => {
            explicitCompact.current = true
            setIsCompact(value => !value)
          }}
          isMobileNavOpen={isMobileNavOpen}
          onMenuClick={openDrawer}
        />
        <main className="page-container" id="main-content" tabIndex={-1}>
          <Outlet />
        </main>
        <footer className="app-footer">
          <strong>NetConfig Auditor</strong>
          <span>Project 4 · Network Automation & Infrastructure as Code</span>
        </footer>
      </div>
    </div>
  )
}
