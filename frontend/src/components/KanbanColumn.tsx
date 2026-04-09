import { useState, useRef, useEffect } from 'react'
import { Droppable, type DraggableProvided } from '@hello-pangea/dnd'
import { columnsApi, COLOR_PALETTE, type Column, type Ticket } from '../lib/api'
import { TicketCard } from './TicketCard'

interface Props {
  column: Column
  tickets: Ticket[]
  warningHours: number
  criticalHours: number
  onTicketClick: (t: Ticket) => void
  onColumnChange: () => void
  onTicketsChange: () => void
  dragProvided: DraggableProvided
  isDragging: boolean
}

// ── Column edit panel ─────────────────────────────────────────────────────────
function ColumnEditPanel({
  column,
  onSave,
  onDelete,
  onClose,
}: {
  column: Column
  onSave: () => void
  onDelete: () => void
  onClose: () => void
}) {
  const [name, setName] = useState(column.name)
  const [color, setColor] = useState(column.color)
  const [reactionEnter, setReactionEnter] = useState(column.slack_reaction_enter ?? '')
  const [reactionLeave, setReactionLeave] = useState(column.slack_reaction_leave ?? '')
  const [saving, setSaving] = useState(false)
  const [confirmDelete, setConfirmDelete] = useState(false)
  const ref = useRef<HTMLDivElement>(null)

  useEffect(() => {
    function handler(e: MouseEvent) {
      if (ref.current && !ref.current.contains(e.target as Node)) onClose()
    }
    document.addEventListener('mousedown', handler)
    return () => document.removeEventListener('mousedown', handler)
  }, [onClose])

  async function handleSave() {
    if (!name.trim()) return
    setSaving(true)
    try {
      await columnsApi.update(column.id, {
        name: name.trim(),
        color,
        slack_reaction_enter: reactionEnter.trim() || null,
        slack_reaction_leave: reactionLeave.trim() || null,
      })
      onSave()
      onClose()
    } finally { setSaving(false) }
  }

  async function handleDelete() {
    if (!confirmDelete) { setConfirmDelete(true); return }
    await columnsApi.delete(column.id)
    onDelete()
    onClose()
  }

  return (
    <div
      ref={ref}
      className="absolute top-10 left-0 z-40 glass-strong rounded-2xl p-4 w-64 animate-spring-in"
    >
      {/* Name */}
      <label className="block text-xs font-medium text-[#8e8e93] mb-1">Nome</label>
      <input
        value={name}
        onChange={e => setName(e.target.value)}
        className="apple-input text-sm mb-3"
      />

      {/* Color picker */}
      <label className="block text-xs font-medium text-[#8e8e93] mb-2">Cor</label>
      <div className="grid grid-cols-8 gap-1 mb-3">
        {COLOR_PALETTE.map(c => (
          <button
            key={c}
            onClick={() => setColor(c)}
            style={{ backgroundColor: c }}
            className={`w-6 h-6 rounded-full transition-transform hover:scale-110 ${
              color === c ? 'ring-2 ring-offset-1 ring-white/80 scale-110 shadow-md' : ''
            }`}
            title={c}
          />
        ))}
      </div>

      {/* Slack reactions */}
      <label className="block text-xs font-medium text-[#8e8e93] mb-1">
        Reação Slack ao <span className="text-[#34C759] font-semibold">entrar</span>
      </label>
      <input
        value={reactionEnter}
        onChange={e => setReactionEnter(e.target.value)}
        placeholder="eyes, white_check_mark..."
        className="apple-input text-xs mb-2 font-mono"
      />
      <label className="block text-xs font-medium text-[#8e8e93] mb-1">
        Reação Slack ao <span className="text-[#FF3B30] font-semibold">sair</span>
      </label>
      <input
        value={reactionLeave}
        onChange={e => setReactionLeave(e.target.value)}
        placeholder="nome do emoji..."
        className="apple-input text-xs mb-4 font-mono"
      />

      <div className="flex items-center gap-2">
        <button
          onClick={handleSave}
          disabled={saving}
          className="apple-btn flex-1 py-1.5"
        >
          {saving ? 'Salvando...' : 'Salvar'}
        </button>
        <button
          onClick={handleDelete}
          className={`px-3 py-1.5 text-xs rounded-[10px] font-medium transition-all ${
            confirmDelete
              ? 'apple-btn-destructive'
              : 'border border-[#FF3B30]/40 text-[#FF3B30] hover:bg-[#FF3B30]/10'
          }`}
        >
          {confirmDelete ? 'Confirmar' : 'Excluir'}
        </button>
      </div>
    </div>
  )
}

// ── Column ─────────────────────────────────────────────────────────────────────
export function KanbanColumn({ column, tickets, warningHours, criticalHours, onTicketClick, onColumnChange, onTicketsChange, dragProvided, isDragging }: Props) {
  const [editing, setEditing] = useState(false)

  const topBorderStyle = { borderTopColor: column.color }

  return (
    <div
      ref={dragProvided.innerRef}
      {...dragProvided.draggableProps}
      className={`glass rounded-2xl flex flex-col min-w-[224px] max-w-[280px] w-full border-t-4 relative flex-shrink-0 transition-all duration-200 ${
        isDragging ? 'shadow-2xl opacity-95' : ''
      }`}
      style={{ ...topBorderStyle, ...dragProvided.draggableProps.style }}
    >
      {/* Header — drag handle */}
      <div
        {...dragProvided.dragHandleProps}
        className="px-3 py-2.5 flex items-center gap-1.5 sticky top-0 rounded-t-2xl z-10 relative cursor-grab active:cursor-grabbing select-none"
        style={{
          background: 'rgba(255,255,255,0.25)',
          borderBottom: '1px solid rgba(255,255,255,0.2)',
        }}
      >
        {/* Grip icon */}
        <svg className="w-3 h-3 text-[#c7c7cc] flex-shrink-0" viewBox="0 0 16 16" fill="currentColor">
          <circle cx="5" cy="4" r="1.2"/><circle cx="11" cy="4" r="1.2"/>
          <circle cx="5" cy="8" r="1.2"/><circle cx="11" cy="8" r="1.2"/>
          <circle cx="5" cy="12" r="1.2"/><circle cx="11" cy="12" r="1.2"/>
        </svg>
        <h2 className="text-xs font-semibold text-[#1d1d1f] dark:text-[#f5f5f7] uppercase tracking-wider leading-tight flex-1 min-w-0 truncate opacity-75">
          {column.name}
        </h2>
        <span
          className="text-xs font-bold rounded-full px-2 py-0.5 min-w-[20px] text-center flex-shrink-0 text-white"
          style={{ background: column.color + 'cc' }}
        >
          {tickets.length}
        </span>
        <button
          onClick={e => { e.stopPropagation(); setEditing(v => !v) }}
          onPointerDown={e => e.stopPropagation()}
          className="flex-shrink-0 text-[#aeaeb2] hover:text-[#1d1d1f] dark:hover:text-[#f5f5f7] transition-colors p-0.5 rounded-md"
          title="Configurar coluna"
        >
          <svg xmlns="http://www.w3.org/2000/svg" className="w-3.5 h-3.5" viewBox="0 0 20 20" fill="currentColor">
            <path d="M13.586 3.586a2 2 0 112.828 2.828l-.793.793-2.828-2.828.793-.793zM11.379 5.793L3 14.172V17h2.828l8.38-8.379-2.83-2.828z" />
          </svg>
        </button>

        {editing && (
          <ColumnEditPanel
            column={column}
            onSave={onColumnChange}
            onDelete={onColumnChange}
            onClose={() => setEditing(false)}
          />
        )}
      </div>

      {/* Cards droppable area */}
      <Droppable droppableId={column.key} type="TICKET">
        {(provided, snapshot) => (
          <div
            ref={provided.innerRef}
            {...provided.droppableProps}
            className={`flex-1 flex flex-col gap-2 p-2 min-h-[80px] rounded-b-2xl transition-colors duration-150 overflow-y-auto ${
              snapshot.isDraggingOver
                ? 'bg-[#007AFF]/10 dark:bg-[#007AFF]/15'
                : ''
            }`}
          >
            {tickets.map((ticket, index) => (
              <TicketCard
                key={ticket.id}
                ticket={ticket}
                index={index}
                warningHours={warningHours}
                criticalHours={criticalHours}
                onClick={onTicketClick}
                onStarChange={onTicketsChange}
              />
            ))}
            {provided.placeholder}
          </div>
        )}
      </Droppable>
    </div>
  )
}
