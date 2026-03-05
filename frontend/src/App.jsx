import { Routes, Route, NavLink, useLocation } from 'react-router-dom'
import { useState } from 'react'
import {
  LayoutDashboard, Database, Search, ShieldCheck,
  Activity, GitBranch, Menu, X, Workflow
} from 'lucide-react'
import clsx from 'clsx'

import Dashboard from './pages/Dashboard'
import Entities from './pages/Entities'
import EntityDetail from './pages/EntityDetail'
import DataQuality from './pages/DataQuality'
import Pipelines from './pages/Pipelines'
import SearchPage from './pages/SearchPage'
import AgentWorkflow from './pages/AgentWorkflow'

const NAV = [
  { to: '/', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/entities/customer', icon: Database, label: 'Entities' },
  { to: '/quality', icon: ShieldCheck, label: 'Data Quality' },
  { to: '/pipelines', icon: Activity, label: 'Pipelines' },
  { to: '/workflows', icon: Workflow, label: 'Agent Workflows' },
  { to: '/search', icon: Search, label: 'Search' },
]

function Sidebar({ open, onClose }) {
  return (
    <aside className={clsx(
      'fixed inset-y-0 left-0 z-30 w-64 bg-twin-900 text-white transition-transform lg:translate-x-0 lg:static lg:inset-auto',
      open ? 'translate-x-0' : '-translate-x-full'
    )}>
      <div className="flex items-center gap-3 px-6 py-5 border-b border-twin-700">
        <div className="w-8 h-8 rounded-lg bg-twin-500 flex items-center justify-center">
          <GitBranch size={18} />
        </div>
        <div>
          <h1 className="font-bold text-lg leading-tight">TwinBPM</h1>
          <p className="text-xs text-twin-300">Governance & Observability</p>
        </div>
        <button className="ml-auto lg:hidden" onClick={onClose}><X size={20} /></button>
      </div>
      <nav className="mt-4 px-3 space-y-1">
        {NAV.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            onClick={onClose}
            className={({ isActive }) => clsx(
              'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors',
              isActive
                ? 'bg-twin-700 text-white'
                : 'text-twin-300 hover:bg-twin-800 hover:text-white'
            )}
          >
            <Icon size={18} />
            {label}
          </NavLink>
        ))}
      </nav>
      <div className="absolute bottom-0 left-0 right-0 p-4 border-t border-twin-700">
        <div className="text-xs text-twin-400">
          <p>Medallion Architecture</p>
          <p className="mt-1">Bronze → Silver → Gold</p>
          <div className="flex gap-1 mt-2">
            <span className="px-1.5 py-0.5 rounded bg-amber-700/50 text-amber-300">B</span>
            <span className="px-1.5 py-0.5 rounded bg-gray-500/50 text-gray-300">S</span>
            <span className="px-1.5 py-0.5 rounded bg-yellow-600/50 text-yellow-300">G</span>
          </div>
        </div>
      </div>
    </aside>
  )
}

export default function App() {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const location = useLocation()

  return (
    <div className="flex h-screen overflow-hidden">
      <Sidebar open={sidebarOpen} onClose={() => setSidebarOpen(false)} />
      {sidebarOpen && <div className="fixed inset-0 bg-black/40 z-20 lg:hidden" onClick={() => setSidebarOpen(false)} />}
      <main className="flex-1 overflow-y-auto">
        <header className="sticky top-0 z-10 bg-white/80 backdrop-blur border-b px-4 py-3 flex items-center gap-3">
          <button className="lg:hidden" onClick={() => setSidebarOpen(true)}>
            <Menu size={22} />
          </button>
          <h2 className="text-sm font-semibold text-gray-600">
            {NAV.find(n => location.pathname.startsWith(n.to) && n.to !== '/')?.label
              || (location.pathname === '/' ? 'Dashboard' : 'Detail')}
          </h2>
        </header>
        <div className="p-4 lg:p-6">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/entities/:type" element={<Entities />} />
            <Route path="/entities/:type/:id" element={<EntityDetail />} />
            <Route path="/quality" element={<DataQuality />} />
            <Route path="/pipelines" element={<Pipelines />} />
            <Route path="/workflows" element={<AgentWorkflow />} />
            <Route path="/search" element={<SearchPage />} />
          </Routes>
        </div>
      </main>
    </div>
  )
}
