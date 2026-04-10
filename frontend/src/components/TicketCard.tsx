import { useState, useEffect, useRef } from 'react'
import { Draggable } from '@hello-pangea/dnd'
import { formatDistanceToNow, parseISO, differenceInHours } from 'date-fns'
import { ptBR } from 'date-fns/locale'
import { ticketsApi, type Ticket } from '../lib/api'

interface Props {
  ticket: Ticket
  index: number
  warningHours: number
  criticalHours: number
  onClick: (ticket: Ticket) => void
  onStarChange: () => void
}

export function TicketCard({ ticket, index, warningHours, criticalHours, onClick, onStarChange }: Props) {
  const [starring, setStarring] = useState(false)
  const [starAnim, setStarAnim] = useState<'promoted' | 'demoted' | null>(null)
  const [starIconAnim, setStarIconAnim] = useState(false)
  const prevStarred = useRef(ticket.is_starred)

  useEffect(() => {
    if (prevStarred.current !== ticket.is_starred) {
      const anim = ticket.is_starred ? 'promoted' : 'demoted'
      setStarAnim(anim)
      setStarIconAnim(true)
      const t = setTimeout(() => { setStarAnim(null); setStarIconAnim(false) }, 700)
      prevStarred.current = ticket.is_starred
      return () => clearTimeout(t)
    }
  }, [ticket.is_starred])

  const age = differenceInHours(new Date(), parseISO(ticket.created_at))
  const isCritical = age >= criticalHours
  const isWarning = !isCritical && age >= warningHours
  const hasActivity = ticket.has_new_activity
  const isManual = ticket.slack_channel_id === 'manual'

  async function handleStar(e: React.MouseEvent) {
    e.stopPropagation()
    if (starring) return
    setStarring(true)
    try {
      await ticketsApi.star(ticket.id, !ticket.is_starred)
      onStarChange()
    } finally { setStarring(false) }
  }

  function handleSlackLink(e: React.MouseEvent) {
    e.stopPropagation()
    if (ticket.channel_permalink) window.open(ticket.channel_permalink, '_blank', 'noopener')
  }

  const ageBorderColor = isCritical ? '#FF3B30' : isWarning ? '#FF9500' : 'transparent'
  const ageBorderStyle = (isCritical || isWarning) ? `4px solid ${ageBorderColor}` : 'none'

  return (
    <Draggable draggableId={String(ticket.id)} index={index}>
      {(provided, snapshot) => (
        <div
          ref={provided.innerRef}
          {...provided.draggableProps}
          {...provided.dragHandleProps}
          onClick={() => onClick(ticket)}
          className={[
            'relative glass-card rounded-2xl p-3 cursor-pointer card-lift',
            hasActivity ? 'ring-2 ring-[#007AFF]/50' : '',
            isCritical ? 'ring-1 ring-[#FF3B30]/30' : '',
            snapshot.isDragging ? 'card-dragging' : '',
            starAnim === 'promoted' ? 'card-promoted' : '',
            starAnim === 'demoted' ? 'card-demoted' : '',
          ].filter(Boolean).join(' ')}
          style={{
            borderLeft: ageBorderStyle,
            ...(provided.draggableProps.style ?? {}),
            // Transition de transform aplicada somente quando não está arrastando,
            // para suavizar o deslocamento dos cards vizinhos sem atrasar o drag.
            ...(!snapshot.isDragging && {
              transition: [
                'transform 220ms cubic-bezier(0.2, 0, 0, 1)',
                provided.draggableProps.style?.transition,
              ].filter(Boolean).join(', '),
            }),
          }}
        >
          {/* New-activity ping */}
          {hasActivity && (
            <span className="absolute -top-1.5 -right-1.5 flex" title="Nova resposta na thread">
              <span className="animate-ping absolute w-3 h-3 rounded-full bg-[#007AFF] opacity-75" />
              <span className="relative w-3 h-3 rounded-full bg-[#007AFF]" />
            </span>
          )}

          {/* Critical pulse overlay */}
          {isCritical && !snapshot.isDragging && (
            <span className="absolute inset-0 rounded-2xl animate-pulse bg-[#FF3B30]/5 pointer-events-none" />
          )}

          {/* Header row */}
          <div className="flex items-start gap-2 mb-2">
            {ticket.author_avatar ? (
              <img src={ticket.author_avatar} alt={ticket.author_name} className="w-7 h-7 rounded-full flex-shrink-0 ring-1 ring-white/50" />
            ) : (
              <div
                className="w-7 h-7 rounded-full flex items-center justify-center text-white text-xs font-bold flex-shrink-0"
                style={{ background: 'linear-gradient(135deg, #007AFF 0%, #5856D6 100%)' }}
              >
                {ticket.author_name.charAt(0).toUpperCase()}
              </div>
            )}
            <div className="min-w-0 flex-1">
              <p className="text-xs font-semibold text-[#1d1d1f] dark:text-[#f5f5f7] truncate">{ticket.author_name}</p>
              <p className="text-xs text-[#8e8e93]">#{ticket.slack_channel_name}</p>
            </div>

            {/* Age badge */}
            {isCritical && (
              <span className="flex-shrink-0 text-xs font-bold text-white px-1.5 py-0.5 rounded-md" style={{ background: '#FF3B30' }}>
                {age}h
              </span>
            )}
            {isWarning && (
              <span className="flex-shrink-0 text-xs font-bold text-white px-1.5 py-0.5 rounded-md" style={{ background: '#FF9500' }}>
                {age}h
              </span>
            )}
          </div>

          <p className="text-xs text-[#3c3c43] dark:text-[#ebebf5] line-clamp-3 mb-2 leading-relaxed">{ticket.message_text}</p>

          {/* Footer row */}
          <div className="flex items-center justify-between gap-1">
            <p className="text-xs text-[#8e8e93] min-w-0 truncate">
              {formatDistanceToNow(parseISO(ticket.created_at), { addSuffix: true, locale: ptBR })}
            </p>

            <div className="flex items-center gap-1 flex-shrink-0">
              {hasActivity && (
                <span className="text-xs font-medium" style={{ color: '#007AFF' }}>nova resp.</span>
              )}

              {/* Slack permalink */}
              {!isManual && ticket.channel_permalink && (
                <button
                  onClick={handleSlackLink}
                  className="w-5 h-5 flex items-center justify-center text-[#c7c7cc] hover:text-[#007AFF] transition-colors rounded"
                  title="Abrir no Slack"
                >
                  <svg viewBox="0 0 24 24" className="w-3.5 h-3.5" fill="currentColor">
                    <path d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" fill="none"/>
                  </svg>
                </button>
              )}

              {/* Star button */}
              <button
                onClick={handleStar}
                disabled={starring}
                className={`w-5 h-5 flex items-center justify-center transition-colors rounded ${
                  ticket.is_starred
                    ? 'text-[#FFCC00]'
                    : 'text-[#c7c7cc] hover:text-[#FFCC00]'
                }`}
                title={ticket.is_starred ? 'Remover prioridade' : 'Marcar como prioridade'}
              >
                {ticket.is_starred ? (
                  <svg viewBox="0 0 24 24" className={`w-4 h-4 ${starIconAnim ? 'star-bounce' : ''}`} fill="currentColor">
                    <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/>
                  </svg>
                ) : (
                  <svg viewBox="0 0 24 24" className={`w-4 h-4 ${starIconAnim ? 'star-bounce' : ''}`} fill="none" stroke="currentColor" strokeWidth="2">
                    <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/>
                  </svg>
                )}
              </button>
            </div>
          </div>
        </div>
      )}
    </Draggable>
  )
}
