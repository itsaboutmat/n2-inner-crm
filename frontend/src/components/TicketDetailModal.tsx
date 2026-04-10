import { useEffect, useRef, useState } from 'react'
import { format, parseISO } from 'date-fns'
import { ptBR } from 'date-fns/locale'
import {
  ticketsApi,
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

// ── Thread bubble ─────────────────────────────────────────────────────────────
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

// ── Timeline entry (stage movements) ─────────────────────────────────────────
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
        className="w-3.5 h-3.5 rounded-full flex-shrink-0 mt-1 z-10"
        style={{
          backgroundColor: dotColor,
          boxShadow: `0 0 0 2px rgba(255,255,255,0.9), 0 0 0 3px ${dotColor}44`,
        }}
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

// ── Move Stage Panel ──────────────────────────────────────────────────────────
function MoveStagePanel({ ticket, columns, onMoved }: { ticket: Ticket; columns: Column[]; onMoved: (s: string) => void }) {
  const [selectedStatus, setSelectedStatus] = useState('')
  const [message, setMessage] = useState('')
  const [moving, setMoving] = useState(false)
  const [result, setResult] = useState<'ok' | 'error' | null>(null)
  const textRef = useRef<HTMLTextAreaElement>(null)
  const isManual = ticket.slack_channel_id === 'manual'

  const otherColumns = columns.filter(c => c.key !== ticket.status)
  const selectedCol = columns.find(c => c.key === selectedStatus)

  function selectColumn(key: string) {
    const next = selectedStatus === key ? '' : key
    setSelectedStatus(next)
    setResult(null)
    if (next) setTimeout(() => textRef.current?.focus(), 80)
  }

  function reset() {
    setSelectedStatus('')
    setMessage('')
    setResult(null)
  }

  async function handleMove() {
    if (!selectedStatus) return
    setMoving(true)
    try {
      await ticketsApi.move(ticket.id, {
        to_status: selectedStatus,
        send_slack: !isManual && !!message.trim(),
        response_text: message.trim() || undefined,
      })
      setResult('ok')
      setTimeout(() => onMoved(selectedStatus), 700)
    } catch {
      setResult('error')
      setMoving(false)
    }
  }

  return (
    <div className="flex-shrink-0 border-t border-black/8 dark:border-white/8 p-4 space-y-3">
      {/* Label row */}
      <div className="flex items-center justify-between">
        <p className="text-xs font-semibold text-[#8e8e93] uppercase tracking-wide">Mover para etapa</p>
        {selectedStatus && (
          <button
            onClick={reset}
            className="text-xs text-[#8e8e93] hover:text-[#1d1d1f] dark:hover:text-white transition-colors"
          >
            Limpar
          </button>
        )}
      </div>

      {/* Column pills */}
      <div className="flex flex-wrap gap-1.5">
        {otherColumns.map(col => {
          const active = selectedStatus === col.key
          return (
            <button
              key={col.key}
              onClick={() => selectColumn(col.key)}
              className="flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium select-none"
              style={{
                backgroundColor: active ? col.color : 'rgba(0,0,0,0.06)',
                color: active ? '#fff' : '#3c3c43',
                transform: active ? 'scale(1.05)' : 'scale(1)',
                boxShadow: active ? `0 2px 10px ${col.color}66` : '0 1px 2px rgba(0,0,0,0.06)',
                transition: 'all 0.2s cubic-bezier(0.34, 1.56, 0.64, 1)',
              }}
            >
              <span
                className="w-1.5 h-1.5 rounded-full flex-shrink-0"
                style={{ backgroundColor: active ? 'rgba(255,255,255,0.75)' : col.color }}
              />
              {col.name}
            </button>
          )
        })}
      </div>

      {/* Message textarea — locked until column selected */}
      <div className="relative">
        <textarea
          ref={textRef}
          value={message}
          onChange={e => setMessage(e.target.value)}
          disabled={!selectedStatus || moving}
          rows={2}
          placeholder={
            selectedStatus
              ? isManual
                ? 'Nota interna (card manual, não envia ao Slack)...'
                : 'Mensagem para a thread do Slack ao mover (opcional)...'
              : '🔒  Selecione uma etapa acima para ativar'
          }
          className="apple-input resize-none text-sm w-full"
          style={{
            opacity: selectedStatus ? 1 : 0.5,
            cursor: selectedStatus ? 'text' : 'not-allowed',
            transition: 'opacity 0.25s ease, box-shadow 0.15s ease, background 0.2s ease',
          }}
        />
      </div>

      {/* Action buttons — appear when column is selected */}
      {selectedStatus && (
        <div className="flex gap-2 animate-fade-up">
          <button onClick={reset} className="apple-btn-ghost py-1.5 px-3 text-xs">
            Cancelar
          </button>
          <button
            onClick={handleMove}
            disabled={moving || result === 'ok'}
            className="apple-btn flex-1 py-1.5 text-xs"
            style={
              result === 'ok'
                ? { background: '#34C759', transition: 'background 0.3s ease' }
                : selectedCol
                  ? { background: selectedCol.color, transition: 'background 0.2s ease' }
                  : {}
            }
          >
            {result === 'ok' ? '✓ Movido!' : moving ? 'Movendo...' : `Mover → ${selectedCol?.name}`}
          </button>
        </div>
      )}

      {result === 'error' && (
        <p className="text-xs animate-fade-up" style={{ color: '#FF3B30' }}>
          Falha ao mover. Tente novamente.
        </p>
      )}
    </div>
  )
}

// ── Status colors ─────────────────────────────────────────────────────────────
const STATUS_DOT_COLOR: Record<string, string> = {
  aberto: '#007AFF',
  aguardando_time_tecnico: '#AF52DE',
  aguardando_resposta_inter_departamento: '#FF9500',
  aguardando_retorno_parceiro_terceiro: '#FFCC00',
  descartado: '#FF3B30',
  finalizado: '#34C759',
}

// ── Main modal ────────────────────────────────────────────────────────────────
export function TicketDetailModal({ ticket, columns, onClose, onDeleted, onMoved }: Props) {
  const [detail, setDetail] = useState<TicketDetail | null>(null)
  const [thread, setThread] = useState<ThreadMessage[] | null>(null)
  const [threadError, setThreadError] = useState<string | null>(null)
  const [starring, setStarring] = useState(false)
  const [isStarred, setIsStarred] = useState(ticket.is_starred)
  const [confirmDelete, setConfirmDelete] = useState(false)
  const [deleting, setDeleting] = useState(false)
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

  async function handleDelete() {
    setDeleting(true)
    try {
      await ticketsApi.delete(ticket.id)
      onDeleted()
    } finally { setDeleting(false) }
  }

  const currentDotColor = STATUS_DOT_COLOR[ticket.status] ?? '#aeaeb2'

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      style={{ background: 'rgba(0,0,0,0.35)', backdropFilter: 'blur(8px)', WebkitBackdropFilter: 'blur(8px)' }}
      onClick={onClose}
    >
      <div
        className="glass-strong rounded-3xl w-full max-w-5xl max-h-[90vh] flex flex-col overflow-hidden animate-spring-in"
        onClick={e => e.stopPropagation()}
      >
        {/* ── Header ── */}
        <div className="px-5 py-3.5 border-b border-black/8 dark:border-white/8 flex items-center gap-3 flex-shrink-0">
          {/* Avatar */}
          {ticket.author_avatar
            ? <img src={ticket.author_avatar} alt={ticket.author_name} className="w-9 h-9 rounded-full ring-2 ring-white/60 flex-shrink-0" />
            : <div
                className="w-9 h-9 rounded-full flex items-center justify-center text-white font-bold text-sm flex-shrink-0"
                style={{ background: 'linear-gradient(135deg, #007AFF 0%, #5856D6 100%)' }}
              >
                {ticket.author_name.charAt(0)}
              </div>
          }

          {/* Name + channel */}
          <div className="flex-1 min-w-0">
            <p className="font-semibold text-[#1d1d1f] dark:text-[#f5f5f7] text-sm leading-tight">{ticket.author_name}</p>
            <p className="text-xs text-[#8e8e93]">#{ticket.slack_channel_name}</p>
          </div>

          {/* Right actions */}
          <div className="flex items-center gap-1.5 flex-shrink-0">
            {/* Current status pill */}
            <div
              className="flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium"
              style={{
                background: `${currentDotColor}18`,
                color: currentDotColor,
                border: `1px solid ${currentDotColor}30`,
              }}
            >
              <span className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: currentDotColor }} />
              {colName(ticket.status)}
            </div>

            {/* Slack link */}
            {!isManual && ticket.channel_permalink && (
              <a
                href={ticket.channel_permalink}
                target="_blank"
                rel="noreferrer"
                className="flex items-center gap-1 text-xs px-2 py-1 rounded-lg hover:bg-black/5 dark:hover:bg-white/5 transition-colors"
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
              className="w-7 h-7 flex items-center justify-center rounded-lg hover:bg-black/8 dark:hover:bg-white/8 transition-colors"
              style={isStarred ? { color: '#FFCC00' } : { color: '#c7c7cc' }}
              title={isStarred ? 'Remover prioridade' : 'Marcar prioridade'}
            >
              {isStarred
                ? <svg viewBox="0 0 24 24" className="w-5 h-5" fill="currentColor"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/></svg>
                : <svg viewBox="0 0 24 24" className="w-5 h-5" fill="none" stroke="currentColor" strokeWidth="2"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/></svg>
              }
            </button>

            {/* Delete — inline confirm */}
            {confirmDelete ? (
              <div className="flex items-center gap-1.5 rounded-xl px-2.5 py-1 animate-spring-in" style={{ background: 'rgba(255,59,48,0.10)', border: '1px solid rgba(255,59,48,0.2)' }}>
                <span className="text-xs font-medium" style={{ color: '#FF3B30' }}>Excluir?</span>
                <button
                  onClick={() => setConfirmDelete(false)}
                  className="text-xs text-[#8e8e93] hover:text-[#1d1d1f] dark:hover:text-white transition-colors px-1"
                >
                  Não
                </button>
                <button
                  onClick={handleDelete}
                  disabled={deleting}
                  className="apple-btn-destructive py-0.5 px-2 text-xs"
                >
                  {deleting ? '...' : 'Sim'}
                </button>
              </div>
            ) : (
              <button
                onClick={() => setConfirmDelete(true)}
                className="w-7 h-7 flex items-center justify-center rounded-lg transition-colors text-[#8e8e93] hover:text-[#FF3B30] hover:bg-[#FF3B30]/8"
                title="Excluir card"
              >
                <svg viewBox="0 0 24 24" className="w-4 h-4" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <polyline points="3 6 5 6 21 6"/>
                  <path d="M19 6l-1 14a2 2 0 01-2 2H8a2 2 0 01-2-2L5 6"/>
                  <path d="M10 11v6M14 11v6"/>
                  <path d="M9 6V4a1 1 0 011-1h4a1 1 0 011 1v2"/>
                </svg>
              </button>
            )}

            {/* Close */}
            <button
              onClick={onClose}
              className="w-7 h-7 flex items-center justify-center rounded-lg transition-colors text-[#8e8e93] hover:text-[#1d1d1f] dark:hover:text-[#f5f5f7] hover:bg-black/8 dark:hover:bg-white/8 text-xl leading-none"
            >
              ×
            </button>
          </div>
        </div>

        {/* ── Body ── */}
        <div className="flex flex-1 overflow-hidden">

          {/* LEFT: Thread messages + Move panel */}
          <div className="flex-1 flex flex-col overflow-hidden">

            {/* Thread / Messages area */}
            <div className="flex-1 overflow-y-auto p-5">
              {isManual ? (
                <div>
                  <p className="text-xs font-semibold text-[#8e8e93] uppercase tracking-wide mb-3">Mensagem</p>
                  <p className="text-sm text-[#3c3c43] dark:text-[#ebebf5] whitespace-pre-wrap leading-relaxed">{ticket.message_text}</p>
                </div>
              ) : thread === null && !threadError ? (
                <div className="flex items-center gap-2 text-sm text-[#8e8e93]">
                  <svg className="animate-spin w-4 h-4 flex-shrink-0" viewBox="0 0 24 24" fill="none">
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
                  <p className="text-xs text-[#8e8e93] mt-4">Sem respostas na thread ainda.</p>
                </div>
              )}
            </div>

            {/* Move stage panel — fixed to bottom of left column */}
            <MoveStagePanel ticket={ticket} columns={columns} onMoved={onMoved} />
          </div>

          {/* RIGHT: Stage movement timeline — liquid glass inner panel */}
          <div className="w-60 flex-shrink-0 flex flex-col overflow-hidden glass-inner-panel">
            {/* Panel header */}
            <div className="px-4 pt-4 pb-3 flex-shrink-0 border-b border-black/6 dark:border-white/6">
              <div className="flex items-center justify-between">
                <p className="text-xs font-semibold text-[#8e8e93] uppercase tracking-wide">Movimentações</p>
                {detail && detail.logs.length > 0 && (
                  <span
                    className="text-xs font-semibold px-1.5 py-0.5 rounded-full"
                    style={{ background: 'rgba(0,122,255,0.12)', color: '#007AFF' }}
                  >
                    {detail.logs.length}
                  </span>
                )}
              </div>
            </div>

            {/* Timeline */}
            <div className="flex-1 overflow-y-auto p-4">
              {!detail ? (
                <div className="flex items-center gap-2 text-xs text-[#8e8e93]">
                  <svg className="animate-spin w-3 h-3 flex-shrink-0" viewBox="0 0 24 24" fill="none">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/>
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z"/>
                  </svg>
                  Carregando...
                </div>
              ) : detail.logs.length === 0 ? (
                <p className="text-xs text-[#8e8e93]">Sem movimentações ainda.</p>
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
    </div>
  )
}
