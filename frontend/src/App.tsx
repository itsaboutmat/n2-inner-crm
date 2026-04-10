import { useEffect, useState, useRef } from 'react'
import { KanbanBoard, type KanbanBoardHandle } from './components/KanbanBoard'
import { SettingsPanel } from './components/SettingsPanel'
import { CreateTicketModal } from './components/CreateTicketModal'
import { useTickets } from './hooks/useTickets'
import { slackApi } from './lib/api'

export default function App() {
  const { tickets, loading, refresh, optimisticUpdate } = useTickets(30_000)
  const [showSettings, setShowSettings] = useState(false)
  const [showCreate, setShowCreate] = useState(false)
  const [syncing, setSyncing] = useState(false)
  const [warningHours, setWarningHours] = useState(24)
  const [criticalHours, setCriticalHours] = useState(72)
  const [dark, setDark] = useState(() => localStorage.getItem('theme') === 'dark')
  const boardRef = useRef<KanbanBoardHandle>(null)

  useEffect(() => {
    if (dark) {
      document.documentElement.classList.add('dark')
      localStorage.setItem('theme', 'dark')
    } else {
      document.documentElement.classList.remove('dark')
      localStorage.setItem('theme', 'light')
    }
  }, [dark])

  async function handleSync() {
    setSyncing(true)
    await slackApi.sync()
    await refresh()
    setSyncing(false)
  }

  return (
    <div className="flex flex-col h-screen overflow-hidden transition-colors">
      {/* ── Glass Navigation Bar ──────────────────────────────────────────────── */}
      <header className="glass sticky top-0 z-50 border-b border-white/30 dark:border-white/10 px-5 py-3 flex items-center justify-between flex-shrink-0">
        <div className="flex items-center gap-3">
          {/* Logo */}
          <div
            className="w-8 h-8 rounded-[10px] flex items-center justify-center flex-shrink-0"
            style={{ background: 'linear-gradient(135deg, #007AFF 0%, #5856D6 100%)' }}
          >
            <span className="text-white font-bold text-xs tracking-tight">N2</span>
          </div>

          <div className="flex items-center gap-2">
            <h1 className="font-semibold text-[#1d1d1f] dark:text-[#f5f5f7] text-sm tracking-tight">
              Inner CRM
            </h1>
            {loading && (
              <span className="text-xs text-[#8e8e93] animate-pulse">Carregando...</span>
            )}
          </div>
        </div>

        <div className="flex items-center gap-2">
          <span className="text-xs text-[#8e8e93] hidden sm:inline tabular-nums">
            {tickets.length} ticket{tickets.length !== 1 ? 's' : ''}
          </span>

          <button onClick={() => setShowCreate(true)} className="apple-btn text-xs px-3 py-1.5">
            + Novo Card
          </button>

          <button
            onClick={() => boardRef.current?.startAddColumn()}
            className="apple-btn-ghost text-xs px-3 py-1.5"
          >
            + Nova coluna
          </button>

          <button
            onClick={handleSync}
            disabled={syncing}
            className="apple-btn-ghost text-xs px-3 py-1.5"
          >
            {syncing ? 'Sincronizando...' : '⟳ Sincronizar'}
          </button>

          <button
            onClick={() => setDark(d => !d)}
            className="apple-btn-ghost text-xs px-3 py-1.5"
            title="Alternar tema"
          >
            {dark ? '☀' : '☾'}
          </button>

          <button
            onClick={() => setShowSettings(true)}
            className="apple-btn-ghost text-xs px-3 py-1.5"
          >
            ⚙ Configurações
          </button>
        </div>
      </header>

      <main className="flex-1 overflow-hidden">
        <KanbanBoard
          ref={boardRef}
          tickets={tickets}
          onRefresh={refresh}
          onOptimisticUpdate={optimisticUpdate}
          warningHours={warningHours}
          criticalHours={criticalHours}
        />
      </main>

      {showCreate && (
        <CreateTicketModal
          onClose={() => setShowCreate(false)}
          onCreated={() => { setShowCreate(false); refresh() }}
        />
      )}

      {showSettings && (
        <SettingsPanel
          onClose={() => setShowSettings(false)}
          onSettingsChange={(w, c) => { setWarningHours(w); setCriticalHours(c) }}
        />
      )}
    </div>
  )
}
