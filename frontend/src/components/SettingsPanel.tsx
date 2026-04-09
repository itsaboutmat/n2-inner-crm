import { useEffect, useState } from 'react'
import { format, parseISO } from 'date-fns'
import { ptBR } from 'date-fns/locale'
import { settingsApi, slackApi, type Channel, type SyncStatus } from '../lib/api'

interface Props {
  onClose: () => void
  onSettingsChange: (warningHours: number, criticalHours: number) => void
}

export function SettingsPanel({ onClose, onSettingsChange }: Props) {
  const [settings, setSettings] = useState<Record<string, string>>({})
  const [channels, setChannels] = useState<Channel[]>([])
  const [syncStatus, setSyncStatus] = useState<SyncStatus>({ last_synced_at: null, error: null })

  const [token, setToken] = useState('')
  const [pollInterval, setPollInterval] = useState('5')
  const [warningHours, setWarningHours] = useState('24')
  const [criticalHours, setCriticalHours] = useState('72')
  const [newChannelId, setNewChannelId] = useState('')
  const [newChannelName, setNewChannelName] = useState('')
  const [syncing, setSyncing] = useState(false)
  const [saving, setSaving] = useState(false)
  const [msg, setMsg] = useState<string | null>(null)

  useEffect(() => {
    Promise.all([settingsApi.get(), settingsApi.listChannels(), slackApi.syncStatus()]).then(
      ([s, ch, ss]) => {
        setSettings(s)
        setChannels(ch)
        setSyncStatus(ss)
        setPollInterval(s.polling_interval ?? '5')
        setWarningHours(s.aging_threshold_warning ?? '24')
        setCriticalHours(s.aging_threshold_critical ?? '72')
      }
    )
  }, [])

  async function saveSettings() {
    setSaving(true)
    try {
      const ops: Promise<unknown>[] = [
        settingsApi.set('polling_interval', pollInterval),
        settingsApi.set('aging_threshold_warning', warningHours),
        settingsApi.set('aging_threshold_critical', criticalHours),
      ]
      if (token) ops.push(settingsApi.set('slack_token', token))
      await Promise.all(ops)
      setMsg('Configurações salvas.')
      onSettingsChange(Number(warningHours), Number(criticalHours))
    } catch {
      setMsg('Erro ao salvar.')
    } finally {
      setSaving(false)
    }
  }

  async function addChannel() {
    if (!newChannelId.trim() || !newChannelName.trim()) return
    await settingsApi.addChannel(newChannelId.trim(), newChannelName.trim())
    const ch = await settingsApi.listChannels()
    setChannels(ch)
    setNewChannelId('')
    setNewChannelName('')
  }

  async function removeChannel(id: string) {
    await settingsApi.removeChannel(id)
    setChannels(prev => prev.filter(c => c.channel_id !== id))
  }

  async function doSync() {
    setSyncing(true)
    const ss = await slackApi.sync()
    setSyncStatus(ss)
    setSyncing(false)
  }

  return (
    <div
      className="fixed inset-0 z-40 flex items-center justify-center p-4"
      style={{ background: 'rgba(0,0,0,0.35)', backdropFilter: 'blur(6px)', WebkitBackdropFilter: 'blur(6px)' }}
      onClick={onClose}
    >
      <div
        className="glass-strong rounded-3xl w-full max-w-xl max-h-[90vh] overflow-y-auto animate-spring-in"
        onClick={e => e.stopPropagation()}
      >
        {/* Header */}
        <div className="px-5 pt-5 pb-4 border-b border-black/8 dark:border-white/8 flex items-center justify-between">
          <h2 className="font-semibold text-[#1d1d1f] dark:text-[#f5f5f7] text-base">Configurações</h2>
          <button
            onClick={onClose}
            className="text-[#8e8e93] hover:text-[#1d1d1f] dark:hover:text-[#f5f5f7] text-xl w-7 h-7 flex items-center justify-center rounded-lg hover:bg-black/8 dark:hover:bg-white/8 transition-colors"
          >
            ×
          </button>
        </div>

        <div className="p-5 space-y-6">
          {/* Slack Token */}
          <section>
            <h3 className="text-xs font-semibold uppercase text-[#8e8e93] tracking-wide mb-2">Slack Token</h3>
            <input
              type="password"
              value={token}
              onChange={e => setToken(e.target.value)}
              placeholder={settings.slack_token ? '(salvo — deixe em branco para não alterar)' : 'xoxp-...'}
              className="apple-input"
            />
          </section>

          {/* Intervalo */}
          <section>
            <h3 className="text-xs font-semibold uppercase text-[#8e8e93] tracking-wide mb-2">Intervalo de Sincronização</h3>
            <div className="flex items-center gap-2">
              <input
                type="number"
                min={1}
                value={pollInterval}
                onChange={e => setPollInterval(e.target.value)}
                className="apple-input w-24"
              />
              <span className="text-sm text-[#8e8e93]">minutos</span>
            </div>
          </section>

          {/* Alertas */}
          <section>
            <h3 className="text-xs font-semibold uppercase text-[#8e8e93] tracking-wide mb-2">Alertas de Antiguidade</h3>
            <div className="flex gap-4">
              <div>
                <label className="text-xs text-[#8e8e93] mb-1.5 block">Amarelo (horas)</label>
                <input
                  type="number"
                  min={1}
                  value={warningHours}
                  onChange={e => setWarningHours(e.target.value)}
                  className="apple-input w-24"
                  style={{ '--focus-color': '#FF9500' } as React.CSSProperties}
                />
              </div>
              <div>
                <label className="text-xs text-[#8e8e93] mb-1.5 block">Vermelho (horas)</label>
                <input
                  type="number"
                  min={1}
                  value={criticalHours}
                  onChange={e => setCriticalHours(e.target.value)}
                  className="apple-input w-24"
                />
              </div>
            </div>
          </section>

          {/* Canais */}
          <section>
            <h3 className="text-xs font-semibold uppercase text-[#8e8e93] tracking-wide mb-2">Canais Monitorados</h3>
            <ul className="space-y-1.5 mb-3">
              {channels.map(ch => (
                <li
                  key={ch.channel_id}
                  className="flex items-center justify-between text-sm rounded-xl px-3 py-2"
                  style={{ background: 'rgba(0,0,0,0.05)' }}
                >
                  <div>
                    <span className="font-medium text-[#1d1d1f] dark:text-[#f5f5f7]">#{ch.channel_name}</span>
                    <span className="text-[#8e8e93] ml-2 text-xs">{ch.channel_id}</span>
                    {ch.last_synced_at && (
                      <span className="text-[#8e8e93] ml-2 text-xs">
                        sync: {format(parseISO(ch.last_synced_at), "dd/MM HH:mm", { locale: ptBR })}
                      </span>
                    )}
                  </div>
                  <button
                    onClick={() => removeChannel(ch.channel_id)}
                    className="text-xs ml-2 hover:underline"
                    style={{ color: '#FF3B30' }}
                  >
                    Remover
                  </button>
                </li>
              ))}
            </ul>
            <div className="flex gap-2">
              <input
                type="text"
                value={newChannelId}
                onChange={e => setNewChannelId(e.target.value)}
                placeholder="ID (C0ABC123)"
                className="apple-input flex-1"
              />
              <input
                type="text"
                value={newChannelName}
                onChange={e => setNewChannelName(e.target.value)}
                placeholder="Nome"
                className="apple-input w-32"
              />
              <button onClick={addChannel} className="apple-btn px-3 py-2">
                Adicionar
              </button>
            </div>
          </section>

          {/* Sincronização */}
          <section>
            <h3 className="text-xs font-semibold uppercase text-[#8e8e93] tracking-wide mb-2">Sincronização</h3>
            <div className="flex items-center gap-3">
              <button
                onClick={doSync}
                disabled={syncing}
                className="apple-btn-ghost"
              >
                {syncing ? 'Sincronizando...' : 'Sincronizar Agora'}
              </button>
              <span className="text-xs text-[#8e8e93]">
                {syncStatus.error ? (
                  <span style={{ color: '#FF3B30' }}>Erro: {syncStatus.error}</span>
                ) : syncStatus.last_synced_at ? (
                  `Última sync: ${format(parseISO(syncStatus.last_synced_at), "dd/MM HH:mm", { locale: ptBR })}`
                ) : (
                  'Nunca sincronizado'
                )}
              </span>
            </div>
          </section>
        </div>

        {/* Footer */}
        <div className="px-5 pb-5 border-t border-black/8 dark:border-white/8 pt-4 flex items-center justify-between">
          {msg && (
            <p className="text-sm" style={{ color: '#34C759' }}>{msg}</p>
          )}
          <div className="ml-auto flex gap-2">
            <button onClick={onClose} className="apple-btn-ghost">
              Fechar
            </button>
            <button onClick={saveSettings} disabled={saving} className="apple-btn">
              {saving ? 'Salvando...' : 'Salvar'}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
