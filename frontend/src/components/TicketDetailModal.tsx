import { useEffect, useRef, useState } from 'react'
import { format, parseISO } from 'date-fns'
import { ptBR } from 'date-fns/locale'
import {
  ticketsApi, slackApi,
  PROXY_BASE,
  type Column, type Ticket, type TicketDetail,
  type ThreadMessage, type FileAttachment, type StatusLogEntry,
} from '../lib/api'

interface Props {
  ticket: Ticket
  columns: Column[]
  onClose: () => void
  onDeleted: () => void
  onMoved: (newStatus: string) => void
}

// ── File preview ─────────────────────────────────────────────────────────────
function FilePreview({ file }: { file: FileAttachment }) {
  const url = file.proxy_url ? PROXY_BASE + file.proxy_url : ''
  if (!url) return null
  if (file.mimetype.startsWith('image/'))
    return (
      <a href={url} target="_blank" rel="noreferrer" className="block mt-2">
        <img src={url} alt={file.name} className="max-h-48 rounded-xl border border-white/30 object-contain" />
        <p className="text-xs text-[#8e8e93] mt-0.5">{file.name}</p>
      </a>
    )
  if (file.mimetype.startsWith('video/'))
    return (
      <div className="mt-2">
        <video src={url} controls className="max-h-48 rounded-xl border border-white/30 w-full" />
        <p className="text-xs text-[#8e8e93] mt-0.5">{file.name}</p>
      </div>
    )
  return (
    <a href={url} target="_blank" rel="noreferrer" className="mt-2 flex items-center gap-2 text-xs hover:underline" style={{ color: '#007AFF' }}>
      <span>📎</span><span>{file.name}</span>
    </a>
  )
}

// ── Thread bubble ────────────────────────────────────────────────────────────
function ThreadBubble({ msg, isFirst }: { msg: ThreadMessage; isFirst: boolean }) {
  const ts = new Date(parseFloat(msg.ts) * 1000)
  return (
    <div className={`flex gap-3 ${isFirst ? '' : 'pt-4 border-t border-black/8 dark:border-white/8'}`}>
      {msg.author_avatar
        ? <img src={msg.author_avatar} alt={msg.author_name} className="w-8 h-8 rounded-full flex-shrink-0 mt-0.5 ring-1 ring-white/50" />
        : <div
            className="w-8 h-8 rounded-full flex items-center justify-center text-white text-xs font-bold flex-shrink-0 mt-0.5"
            style={{ background: 'linear-gradient(135deg, #007AFF 0%, #5856D6 100%)' }}
          >
            {msg.author_name.charAt(0).toUpperCase()}
          </div>
      }
      <div className="flex-1 min-w-0">
        <div className="flex items-baseline gap-2 mb-1">
          <span className="text-xs font-semibold text-[#1d1d1f] dark:text-[#f5f5f7]">{msg.author_name}</span>
          {isFirst && (
            <span className="text-xs px-1.5 py-0.5 rounded-md font-medium text-white" style={{ background: '#007AFF' }}>
              Autor
            </span>
          )}
          <span className="text-xs text-[#8e8e93] ml-auto flex-shrink-0">{format(ts, "dd/MM/yy 'às' HH:mm", { locale: ptBR })}</span>
        </div>
        {msg.text && <p className="text-sm text-[#3c3c43] dark:text-[#ebebf5] whitespace-pre-wrap leading-relaxed">{msg.text}</p>}
        {msg.files.map(f => <FilePreview key={f.id} file={f} />)}
      </div>
    </div>
  )
}

// ── Timeline entry ────────────────────────────────────────────────────────────
const STATUS_DOT: Record<string, string> = {
  aberto: '#007AFF',
  aguardando_time_tecnico: '#AF52DE',
  aguardando_resposta_inter_departamento: '#FF9500',
  aguardando_retorno_parceiro_terceiro: '#FFCC00',
  descartado: '#FF3B30',
  finalizado: '#34C759',
}
const EVENT_LABEL: Record<string, string> = {
  abertura: 'Abertura', movimentacao: 'Movimentação', mensagem: 'Mensagem',
}

function TimelineEntry({ log, isLast, columnName }: { log: StatusLogEntry; isLast: boolean; columnName: (k: string) => string }) {
  const dotColor = STATUS_DOT[log.to_status] ?? '#aeaeb2'
  return (
    <div className="flex gap-3 relative">
      {!isLast && <div className="absolute left-[7px] top-5 bottom-0 w-0.5 bg-black/10 dark:bg-white/10" />}
      <div
        className="w-3.5 h-3.5 rounded-full flex-shrink-0 mt-1 ring-2 ring-white dark:ring-[#1c1c1e] z-10"
        style={{ backgroundColor: dotColor }}
      />
      <div className="pb-4 flex-1 min-w-0">
        <div className="flex items-start justify-between gap-1 mb-0.5">
          <div>
            <p className="text-xs font-semibold text-[#3c3c43] dark:text-[#ebebf5] leading-tight">
              {EVENT_LABEL[log.event_type] ?? log.event_type}
            </p>
            {log.event_type !== 'abertura' && log.from_status && (
              <p className="text-xs text-[#8e8e93] leading-tight">
                <span className="line-through">{columnName(log.from_status)}</span>{' → '}{columnName(log.to_status)}
              </p>
            )}
            <p className="text-xs text-[#8e8e93] mt-0.5">{log.changed_by}</p>
          </div>
          <span className="text-xs text-[#8e8e93] flex-shrink-0 text-right whitespace-pre-line leading-tight">
            {format(parseISO(log.timestamp), "dd/MM\nHH:mm", { locale: ptBR })}
          </span>
        </div>
        {log.response_text && (
          <p className="text-xs text-[#8e8e93] italic mt-1 bg-black/5 dark:bg-white/5 rounded-lg px-2 py-1 line-clamp-3">
            "{log.response_text}"
          </p>
        )}
        {log.media_filename && <p className="text-xs text-[#8e8e93] mt-1">📎 {log.media_filename}</p>}
      </div>
    </div>
  )
}

// ── Send Slack panel ──────────────────────────────────────────────────────────
function SendSlackPanel({ ticketId, isManual }: { ticketId: number; isManual: boolean }) {
  const [active, setActive] = useState(false)
  const [text, setText] = useState('')
  const [files, setFiles] = useState<Array<{ file: File; filename?: string; uploading: boolean; error?: string }>>([])
  const [sending, setSending] = useState(false)
  const [result, setResult] = useState<'ok' | 'error' | null>(null)
  const fileRef = useRef<HTMLInputElement>(null)

  if (isManual) return null

  async function addFile(e: React.ChangeEvent<HTMLInputElement>) {
    const chosen = Array.from(e.target.files ?? [])
    e.target.value = ''
    const entries = chosen.map(f => ({ file: f, uploading: true }))
    setFiles(prev => [...prev, ...entries])
    for (const f of chosen) {
      try {
        const res = await slackApi.upload(f)
        setFiles(prev => prev.map(u => u.file === f ? { ...u, uploading: false, filename: res.filename } : u))
      } catch {
        setFiles(prev => prev.map(u => u.file === f ? { ...u, uploading: false, error: 'falha' } : u))
      }
    }
  }

  async function handleSend() {
    if (!text.trim()) return
    setSending(true)
    try {
      await ticketsApi.sendSlack(ticketId, {
        text,
        media_filenames: files.filter(f => f.filename && !f.error).map(f => f.filename!),
      })
      setText('')
      setFiles([])
      setActive(false)
      setResult('ok')
      setTimeout(() => setResult(null), 3000)
    } catch { setResult('error') }
    finally { setSending(false) }
  }

  return (
    <div className="border-t border-black/8 dark:border-white/8 p-4">
      {!active ? (
        <button
          onClick={() => setActive(true)}
          className="w-full text-left text-xs text-[#8e8e93] bg-black/5 dark:bg-white/5 rounded-xl px-3 py-2.5 transition-colors hover:bg-black/8 dark:hover:bg-white/8"
        >
          ✉ Escrever mensagem na thread do Slack...
        </button>
      ) : (
        <div className="space-y-2">
          <textarea
            autoFocus
            value={text}
            onChange={e => setText(e.target.value)}
            rows={3}
            className="apple-input resize-none text-sm"
            placeholder="Mensagem para a thread..."
          />

          {files.length > 0 && (
            <ul className="space-y-1">
              {files.map((f, i) => (
                <li key={i} className="flex items-center gap-2 text-xs bg-black/5 dark:bg-white/5 rounded-lg px-2 py-1">
                  <span className="flex-1 truncate">{f.file.name}</span>
                  {f.uploading && <span className="text-[#8e8e93]">uploading...</span>}
                  {f.error && <span style={{ color: '#FF3B30' }}>{f.error}</span>}
                  {!f.uploading && !f.error && <span style={{ color: '#34C759' }}>✓</span>}
                  <button onClick={() => setFiles(prev => prev.filter((_, j) => j !== i))} className="text-[#aeaeb2] hover:text-[#FF3B30]">✕</button>
                </li>
              ))}
            </ul>
          )}

          <div className="flex items-center gap-2">
            <button onClick={() => fileRef.current?.click()} className="text-xs text-[#8e8e93] hover:text-[#007AFF]">📎 Anexar</button>
            <input ref={fileRef} type="file" multiple accept="image/*,video/*,.pdf" onChange={addFile} className="hidden" />
            <div className="flex-1" />
            <button onClick={() => { setActive(false); setText(''); setFiles([]) }} className="text-xs text-[#8e8e93] hover:text-[#1d1d1f] px-2">Cancelar</button>
            <button
              onClick={handleSend}
              disabled={sending || !text.trim() || files.some(f => f.uploading)}
              className="apple-btn py-1.5"
            >
              {sending ? 'Enviando...' : 'Enviar'}
            </button>
          </div>
        </div>
      )}
      {result === 'ok' && <p className="text-xs mt-1" style={{ color: '#34C759' }}>Mensagem enviada!</p>}
      {result === 'error' && <p className="text-xs mt-1" style={{ color: '#FF3B30' }}>Falha ao enviar. Tente novamente.</p>}
    </div>
  )
}

// ── Action dropdown ───────────────────────────────────────────────────────────
function ActionDropdown({
  ticket, columns, onMoved, onDeleted,
}: {
  ticket: Ticket
  columns: Column[]
  onMoved: (s: string) => void
  onDeleted: () => void
}) {
  const [open, setOpen] = useState(false)
  const [view, setView] = useState<'menu' | 'move' | 'delete'>('menu')
  const [selectedStatus, setSelectedStatus] = useState('')
  const [deleting, setDeleting] = useState(false)
  const ref = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!open) return
    function h(e: MouseEvent) {
      if (ref.current && !ref.current.contains(e.target as Node)) { setOpen(false); setView('menu') }
    }
    document.addEventListener('mousedown', h)
    return () => document.removeEventListener('mousedown', h)
  }, [open])

  async function handleMove() {
    if (!selectedStatus || selectedStatus === ticket.status) return
    await ticketsApi.quickMove(ticket.id, { to_status: selectedStatus, from_status: ticket.status })
    await ticketsApi.confirmMove(ticket.id, { from_status: ticket.status, to_status: selectedStatus, moved_at: new Date().toISOString() })
    setOpen(false)
    setView('menu')
    onMoved(selectedStatus)
  }

  async function handleDelete() {
    setDeleting(true)
    try {
      await ticketsApi.delete(ticket.id)
      onDeleted()
    } finally { setDeleting(false) }
  }

  return (
    <div className="relative" ref={ref}>
      <button
        onClick={() => { setOpen(o => !o); setView('menu') }}
        className="text-[#8e8e93] hover:text-[#1d1d1f] dark:hover:text-[#f5f5f7] w-7 h-7 flex items-center justify-center rounded-lg hover:bg-black/8 dark:hover:bg-white/8 text-lg leading-none transition-colors"
        title="Ações"
      >
        ⋮
      </button>

      {open && (
        <div className="absolute right-0 top-9 z-50 glass-strong rounded-2xl w-52 py-1.5 animate-spring-in overflow-hidden">
          {view === 'menu' && (
            <>
              <button
                onClick={() => setView('move')}
                className="w-full text-left px-4 py-2.5 text-sm text-[#1d1d1f] dark:text-[#f5f5f7] hover:bg-black/5 dark:hover:bg-white/5 flex items-center gap-2 transition-colors"
              >
                <span>↔</span> Mover para...
              </button>
              <div className="border-t border-black/8 dark:border-white/8 my-0.5" />
              <button
                onClick={() => setView('delete')}
                className="w-full text-left px-4 py-2.5 text-sm flex items-center gap-2 hover:bg-[#FF3B30]/10 transition-colors"
                style={{ color: '#FF3B30' }}
              >
                <span>🗑</span> Excluir card
              </button>
            </>
          )}

          {view === 'move' && (
            <div className="p-3 space-y-2">
              <p className="text-xs font-semibold text-[#8e8e93] uppercase tracking-wide mb-2">Mover para</p>
              <select
                value={selectedStatus}
                onChange={e => setSelectedStatus(e.target.value)}
                className="apple-input text-sm"
              >
                <option value="">Selecionar coluna...</option>
                {columns.filter(c => c.key !== ticket.status).map(c => (
                  <option key={c.key} value={c.key}>{c.name}</option>
                ))}
              </select>
              <div className="flex gap-2">
                <button onClick={() => setView('menu')} className="apple-btn-ghost flex-1 py-1.5">Voltar</button>
                <button onClick={handleMove} disabled={!selectedStatus} className="apple-btn flex-1 py-1.5">Mover</button>
              </div>
            </div>
          )}

          {view === 'delete' && (
            <div className="p-3 space-y-2">
              <p className="text-sm text-[#1d1d1f] dark:text-[#f5f5f7]">Excluir este card permanentemente?</p>
              <div className="flex gap-2">
                <button onClick={() => setView('menu')} className="apple-btn-ghost flex-1 py-1.5">Cancelar</button>
                <button onClick={handleDelete} disabled={deleting} className="apple-btn-destructive flex-1 py-1.5">
                  {deleting ? 'Excluindo...' : 'Excluir'}
                </button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

// ── Main modal ────────────────────────────────────────────────────────────────
const STATUS_DOT_COLOR: Record<string, string> = {
  aberto: '#007AFF',
  aguardando_time_tecnico: '#AF52DE',
  aguardando_resposta_inter_departamento: '#FF9500',
  aguardando_retorno_parceiro_terceiro: '#FFCC00',
  descartado: '#FF3B30',
  finalizado: '#34C759',
}

export function TicketDetailModal({ ticket, columns, onClose, onDeleted, onMoved }: Props) {
  const [detail, setDetail] = useState<TicketDetail | null>(null)
  const [thread, setThread] = useState<ThreadMessage[] | null>(null)
  const [threadError, setThreadError] = useState<string | null>(null)
  const [starring, setStarring] = useState(false)
  const [isStarred, setIsStarred] = useState(ticket.is_starred)
  const isManual = ticket.slack_channel_id === 'manual'

  const colName = (key: string) => columns.find(c => c.key === key)?.name ?? key

  useEffect(() => {
    ticketsApi.get(ticket.id).then(setDetail)
    if (!isManual) {
      ticketsApi.getThread(ticket.id)
        .then(setThread)
        .catch(() => setThreadError('Não foi possível carregar a thread.'))
    }
  }, [ticket.id, isManual])

  async function handleStar(e: React.MouseEvent) {
    e.stopPropagation()
    if (starring) return
    setStarring(true)
    try {
      await ticketsApi.star(ticket.id, !isStarred)
      setIsStarred(s => !s)
    } finally { setStarring(false) }
  }

  const currentDotColor = STATUS_DOT_COLOR[ticket.status] ?? '#aeaeb2'

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4" style={{ background: 'rgba(0,0,0,0.35)', backdropFilter: 'blur(6px)', WebkitBackdropFilter: 'blur(6px)' }} onClick={onClose}>
      <div
        className="glass-strong rounded-3xl w-full max-w-5xl max-h-[90vh] flex flex-col overflow-hidden animate-spring-in"
        onClick={e => e.stopPropagation()}
      >
        {/* Header */}
        <div className="p-4 border-b border-black/8 dark:border-white/8 flex items-center gap-3 flex-shrink-0">
          {ticket.author_avatar
            ? <img src={ticket.author_avatar} alt={ticket.author_name} className="w-9 h-9 rounded-full ring-1 ring-white/50" />
            : <div
                className="w-9 h-9 rounded-full flex items-center justify-center text-white font-bold text-sm"
                style={{ background: 'linear-gradient(135deg, #007AFF 0%, #5856D6 100%)' }}
              >
                {ticket.author_name.charAt(0)}
              </div>
          }
          <div className="flex-1 min-w-0">
            <p className="font-semibold text-[#1d1d1f] dark:text-[#f5f5f7] text-sm">{ticket.author_name}</p>
            <p className="text-xs text-[#8e8e93]">#{ticket.slack_channel_name}</p>
          </div>

          <div className="flex items-center gap-2 flex-shrink-0">
            {/* Status dot + name */}
            <div className="flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full" style={{ backgroundColor: currentDotColor }} />
              <span className="text-xs text-[#8e8e93]">{colName(ticket.status)}</span>
            </div>

            {/* Slack link */}
            {!isManual && ticket.channel_permalink && (
              <a
                href={ticket.channel_permalink}
                target="_blank"
                rel="noreferrer"
                className="flex items-center gap-1 text-xs hover:underline"
                style={{ color: '#007AFF' }}
                title="Abrir no Slack"
              >
                <svg viewBox="0 0 24 24" className="w-3.5 h-3.5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14"/>
                </svg>
                Slack
              </a>
            )}

            {/* Star */}
            <button
              onClick={handleStar}
              disabled={starring}
              className={`w-7 h-7 flex items-center justify-center rounded-lg hover:bg-black/8 dark:hover:bg-white/8 transition-colors ${
                isStarred ? '' : 'text-[#c7c7cc] hover:text-[#FFCC00]'
              }`}
              style={isStarred ? { color: '#FFCC00' } : {}}
              title={isStarred ? 'Remover prioridade' : 'Marcar prioridade'}
            >
              {isStarred
                ? <svg viewBox="0 0 24 24" className="w-5 h-5" fill="currentColor"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/></svg>
                : <svg viewBox="0 0 24 24" className="w-5 h-5" fill="none" stroke="currentColor" strokeWidth="2"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/></svg>
              }
            </button>

            {/* Action dropdown */}
            <ActionDropdown
              ticket={{ ...ticket, is_starred: isStarred }}
              columns={columns}
              onMoved={onMoved}
              onDeleted={onDeleted}
            />

            <button
              onClick={onClose}
              className="text-[#8e8e93] hover:text-[#1d1d1f] dark:hover:text-[#f5f5f7] text-xl leading-none w-7 h-7 flex items-center justify-center rounded-lg hover:bg-black/8 dark:hover:bg-white/8 transition-colors"
            >
              ×
            </button>
          </div>
        </div>

        {/* Body */}
        <div className="flex flex-1 overflow-hidden">
          {/* LEFT: Thread */}
          <div className="flex-1 flex flex-col overflow-hidden border-r border-black/8 dark:border-white/8">
            <div className="flex-1 overflow-y-auto p-5 space-y-4">
              {isManual ? (
                <div>
                  <p className="text-xs font-semibold text-[#8e8e93] uppercase tracking-wide mb-3">Mensagem</p>
                  <p className="text-sm text-[#3c3c43] dark:text-[#ebebf5] whitespace-pre-wrap leading-relaxed">{ticket.message_text}</p>
                </div>
              ) : thread === null && !threadError ? (
                <div className="flex items-center gap-2 text-sm text-[#8e8e93]">
                  <svg className="animate-spin w-4 h-4" viewBox="0 0 24 24" fill="none">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/>
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z"/>
                  </svg>
                  Carregando thread...
                </div>
              ) : threadError ? (
                <p className="text-sm" style={{ color: '#FF3B30' }}>{threadError}</p>
              ) : thread && thread.length > 0 ? (
                <div>
                  <p className="text-xs font-semibold text-[#8e8e93] uppercase tracking-wide mb-4">
                    Thread · {thread.length} mensage{thread.length !== 1 ? 'ns' : 'm'}
                  </p>
                  <div className="space-y-4">
                    {thread.map((msg, i) => <ThreadBubble key={msg.ts} msg={msg} isFirst={i === 0} />)}
                  </div>
                </div>
              ) : (
                <div>
                  <p className="text-xs font-semibold text-[#8e8e93] uppercase tracking-wide mb-3">Mensagem</p>
                  <p className="text-sm text-[#3c3c43] dark:text-[#ebebf5] whitespace-pre-wrap leading-relaxed">{ticket.message_text}</p>
                  <p className="text-xs text-[#8e8e93] mt-4">Sem respostas na thread.</p>
                </div>
              )}
            </div>

            <SendSlackPanel ticketId={ticket.id} isManual={isManual} />
          </div>

          {/* RIGHT: Timeline */}
          <div className="w-64 flex-shrink-0 overflow-y-auto p-4" style={{ background: 'rgba(0,0,0,0.04)' }}>
            <p className="text-xs font-semibold text-[#8e8e93] uppercase tracking-wide mb-4">Histórico</p>
            {!detail ? (
              <p className="text-xs text-[#8e8e93]">Carregando...</p>
            ) : detail.logs.length === 0 ? (
              <p className="text-xs text-[#8e8e93]">Sem movimentações.</p>
            ) : (
              detail.logs.map((log, i) => (
                <TimelineEntry
                  key={log.id}
                  log={log}
                  isLast={i === detail.logs.length - 1}
                  columnName={colName}
                />
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
