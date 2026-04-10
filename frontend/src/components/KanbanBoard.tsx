import { useState, useRef, useEffect, useLayoutEffect, useCallback, forwardRef, useImperativeHandle } from 'react'
import { DragDropContext, Droppable, Draggable, type DropResult } from '@hello-pangea/dnd'
import { columnsApi, ticketsApi, type Column, type Ticket } from '../lib/api'
import { KanbanColumn } from './KanbanColumn'
import { TicketDetailModal } from './TicketDetailModal'

interface Props {
  tickets: Ticket[]
  onRefresh: () => void
  onOptimisticUpdate: (updater: (prev: Ticket[]) => Ticket[]) => void
  warningHours: number
  criticalHours: number
}

interface PendingMove {
  fromStatus: string
  toStatus: string
  movedAt: Date
  timer: ReturnType<typeof setTimeout>
}

/** Sort tickets: starred first (by column_position), then non-starred (by column_position). */
function sortTickets(tickets: Ticket[]): Ticket[] {
  return [...tickets].sort((a, b) => {
    if (a.is_starred !== b.is_starred) return a.is_starred ? -1 : 1
    return a.column_position - b.column_position
  })
}

/** Compute new positions after a drag inside or across columns.
 *  Returns array of {id, column_position} for every card whose position changed. */
function computePositions(
  allTickets: Ticket[],
  movedId: number,
  toStatus: string,
  toIndex: number,
  movedIsStarred: boolean
): Array<{ id: number; column_position: number }> {
  // Cards in destination column (excluding the moved card)
  const destCards = allTickets
    .filter(t => t.status === toStatus && t.id !== movedId)
    .sort((a, b) => {
      if (a.is_starred !== b.is_starred) return a.is_starred ? -1 : 1
      return a.column_position - b.column_position
    })

  // Insert moved card at toIndex
  const inserted = [...destCards]
  inserted.splice(toIndex, 0, { id: movedId, is_starred: movedIsStarred, column_position: toIndex } as Ticket)

  // Enforce star priority: starred always before non-starred
  const starred = inserted.filter(t => t.id === movedId ? movedIsStarred : t.is_starred)
  const nonStarred = inserted.filter(t => t.id === movedId ? !movedIsStarred : !t.is_starred)
  const ordered = [...starred, ...nonStarred]

  // Assign sequential positions 0..N and return changed ones
  return ordered.map((t, idx) => ({ id: t.id, column_position: idx }))
}

export interface KanbanBoardHandle {
  startAddColumn: () => void
}

export const KanbanBoard = forwardRef<KanbanBoardHandle, Props>(
function KanbanBoard({ tickets, onRefresh, onOptimisticUpdate, warningHours, criticalHours }: Props, ref) {
  const [columns, setColumns] = useState<Column[]>([])
  const [selectedTicket, setSelectedTicket] = useState<Ticket | null>(null)
  const [addingColumn, setAddingColumn] = useState(false)
  const [newColName, setNewColName] = useState('')
  const [addingColSaving, setAddingColSaving] = useState(false)
  const newColInputRef = useRef<HTMLInputElement>(null)
  const scrollRef = useRef<HTMLDivElement>(null)
  const [canScrollLeft, setCanScrollLeft] = useState(false)
  const [canScrollRight, setCanScrollRight] = useState(false)
  // pendingMoves: ticketId → move info + timer
  const pendingMoves = useRef(new Map<number, PendingMove>())

  useImperativeHandle(ref, () => ({
    startAddColumn: () => setAddingColumn(true)
  }))

  const loadColumns = useCallback(async () => {
    try {
      const cols = await columnsApi.list()
      setColumns(cols)
    } catch { /* keep previous */ }
  }, [])

  useEffect(() => { loadColumns() }, [loadColumns])

  const updateScrollState = useCallback(() => {
    const el = scrollRef.current
    if (!el) return
    setCanScrollLeft(el.scrollLeft > 8)
    setCanScrollRight(el.scrollLeft < el.scrollWidth - el.clientWidth - 8)
  }, [])

  // Recalculate whenever columns change (new column added, etc.)
  useLayoutEffect(() => { updateScrollState() }, [columns, updateScrollState])

  function scrollBoard(delta: number) {
    scrollRef.current?.scrollBy({ left: delta, behavior: 'smooth' })
  }

  useEffect(() => {
    if (addingColumn) newColInputRef.current?.focus()
  }, [addingColumn])

  async function handleAddColumn() {
    if (!newColName.trim()) return
    setAddingColSaving(true)
    try {
      await columnsApi.create({ name: newColName.trim(), color: '#007AFF' })
      setNewColName('')
      setAddingColumn(false)
      loadColumns()
    } finally { setAddingColSaving(false) }
  }

  async function onDragEnd(result: DropResult) {
    if (!result.destination) return

    // ── Column reorder ──────────────────────────────────────────────────────
    if (result.type === 'COLUMN') {
      const fromIdx = result.source.index
      const toIdx = result.destination.index
      if (fromIdx === toIdx) return
      const reordered = Array.from(columns)
      const [moved] = reordered.splice(fromIdx, 1)
      reordered.splice(toIdx, 0, moved)
      setColumns(reordered) // optimistic
      const items = reordered.map((col, idx) => ({ id: col.id, column_position: idx }))
      try {
        await columnsApi.batchPosition(items)
      } catch (err) {
        console.error('Erro ao salvar ordem das colunas:', err)
        loadColumns() // revert on error
      }
      return
    }

    const fromStatus = result.source.droppableId
    const toStatus = result.destination.droppableId
    const fromIdx = result.source.index
    const toIdx = result.destination.index
    if (fromStatus === toStatus && fromIdx === toIdx) return

    const ticketId = parseInt(result.draggableId)
    const movedTicket = tickets.find(t => t.id === ticketId)
    if (!movedTicket) return

    // Compute new positions for destination column
    const positions = computePositions(tickets, ticketId, toStatus, toIdx, movedTicket.is_starred)

    if (fromStatus === toStatus) {
      // Within-column reorder: optimistic update then persist
      onOptimisticUpdate(prev => prev.map(t => {
        const p = positions.find(p => p.id === t.id)
        return p ? { ...t, column_position: p.column_position } : t
      }))
      ticketsApi.batchPosition(positions).catch(onRefresh) // revert on error
      return
    }

    // Cross-column move ──────────────────────────────────────────────────────
    const movedAtPos = positions.find(p => p.id === ticketId)?.column_position ?? toIdx

    // Optimistic update: apply new status and positions locally — no server fetch
    onOptimisticUpdate(prev => prev.map(t => {
      if (t.id === ticketId) return { ...t, status: toStatus, column_position: movedAtPos }
      const p = positions.find(p => p.id === t.id)
      return p ? { ...t, column_position: p.column_position } : t
    }))

    // Persist to backend
    try {
      await ticketsApi.quickMove(ticketId, {
        to_status: toStatus,
        from_status: fromStatus,
        column_position: movedAtPos,
      })
      const otherPositions = positions.filter(p => p.id !== ticketId)
      if (otherPositions.length) await ticketsApi.batchPosition(otherPositions)
    } catch {
      onRefresh() // revert on error
      return
    }

    // ── 1-minute timer logic ────────────────────────────────────────────────
    const movedAt = new Date()
    const existing = pendingMoves.current.get(ticketId)

    if (existing) {
      clearTimeout(existing.timer)
      // If moving back to original column: revert without logging
      if (toStatus === existing.fromStatus) {
        pendingMoves.current.delete(ticketId)
        return
      }
      // Moving to a third column: immediately log the previous move
      try {
        await ticketsApi.confirmMove(ticketId, {
          from_status: existing.fromStatus,
          to_status: existing.toStatus,
          moved_at: existing.movedAt.toISOString(),
        })
      } catch { /* non-critical */ }
      pendingMoves.current.delete(ticketId)
    }

    // Start new 1-minute timer
    const timer = setTimeout(async () => {
      try {
        await ticketsApi.confirmMove(ticketId, {
          from_status: fromStatus,
          to_status: toStatus,
          moved_at: movedAt.toISOString(),
        })
      } catch { /* non-critical */ }
      pendingMoves.current.delete(ticketId)
      onRefresh()
    }, 60_000)

    pendingMoves.current.set(ticketId, { fromStatus, toStatus, movedAt, timer })
  }

  // Group tickets by status, sorted within each group
  const byStatus: Record<string, Ticket[]> = {}
  for (const col of columns) byStatus[col.key] = []
  for (const t of tickets) {
    if (byStatus[t.status]) byStatus[t.status].push(t)
    else {
      // ticket's status column may have been deleted — put in first column
      const firstKey = columns[0]?.key
      if (firstKey) {
        if (!byStatus[firstKey]) byStatus[firstKey] = []
        byStatus[firstKey].push(t)
      }
    }
  }
  for (const key of Object.keys(byStatus)) {
    byStatus[key] = sortTickets(byStatus[key])
  }

  return (
    <>
      {/* ── Board wrapper ─────────────────────────────────────────────────────── */}
      <div className="relative h-full flex flex-col">

        {/* Left scroll arrow */}
        {canScrollLeft && (
          <button
            onClick={() => scrollBoard(-320)}
            className="absolute left-0 top-0 bottom-0 z-30 flex items-center px-1
              bg-gradient-to-r from-slate-200/90 dark:from-slate-900/90 to-transparent
              text-slate-500 dark:text-slate-400 hover:text-indigo-500 dark:hover:text-indigo-400
              transition-colors group"
            aria-label="Rolar para esquerda"
          >
            <span className="w-7 h-7 flex items-center justify-center rounded-full bg-white dark:bg-slate-800 shadow group-hover:shadow-md transition-shadow">
              <svg className="w-4 h-4" viewBox="0 0 20 20" fill="currentColor">
                <path fillRule="evenodd" d="M12.707 5.293a1 1 0 010 1.414L9.414 10l3.293 3.293a1 1 0 01-1.414 1.414l-4-4a1 1 0 010-1.414l4-4a1 1 0 011.414 0z" clipRule="evenodd"/>
              </svg>
            </span>
          </button>
        )}

        {/* Right scroll arrow */}
        {canScrollRight && (
          <button
            onClick={() => scrollBoard(320)}
            className="absolute right-0 top-0 bottom-0 z-30 flex items-center px-1
              bg-gradient-to-l from-slate-200/90 dark:from-slate-900/90 to-transparent
              text-slate-500 dark:text-slate-400 hover:text-indigo-500 dark:hover:text-indigo-400
              transition-colors group"
            aria-label="Rolar para direita"
          >
            <span className="w-7 h-7 flex items-center justify-center rounded-full bg-white dark:bg-slate-800 shadow group-hover:shadow-md transition-shadow">
              <svg className="w-4 h-4" viewBox="0 0 20 20" fill="currentColor">
                <path fillRule="evenodd" d="M7.293 14.707a1 1 0 010-1.414L10.586 10 7.293 6.707a1 1 0 011.414-1.414l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0z" clipRule="evenodd"/>
              </svg>
            </span>
          </button>
        )}

        <DragDropContext onDragEnd={onDragEnd}>
          {/* Scrollable board — native scrollbar hidden */}
          <div
            ref={scrollRef}
            onScroll={updateScrollState}
            className="board-scroll flex gap-4 overflow-x-auto overflow-y-clip pb-4 px-5 pt-3 h-full items-start"
          >
            <Droppable droppableId="BOARD" type="COLUMN" direction="horizontal">
              {(provided) => (
                <div
                  className="flex gap-4 h-full"
                  ref={provided.innerRef}
                  {...provided.droppableProps}
                >
                  {columns.map((col, idx) => (
                    <Draggable key={col.id} draggableId={`col-${col.id}`} index={idx}>
                      {(dragProvided, dragSnapshot) => (
                        <KanbanColumn
                          column={col}
                          tickets={byStatus[col.key] ?? []}
                          warningHours={warningHours}
                          criticalHours={criticalHours}
                          onTicketClick={t => setSelectedTicket(t)}
                          onColumnChange={loadColumns}
                          onTicketsChange={onRefresh}
                          dragProvided={dragProvided}
                          isDragging={dragSnapshot.isDragging}
                        />
                      )}
                    </Draggable>
                  ))}
                  {provided.placeholder}
                </div>
              )}
            </Droppable>

            {/* Add column form — triggered from top bar */}
            {addingColumn && (
              <div className="flex-shrink-0 flex items-start pt-1 relative z-10">
                <div className="w-[220px] glass rounded-2xl p-3 border-2 border-[#007AFF]/40 flex flex-col gap-2">
                  <input
                    ref={newColInputRef}
                    value={newColName}
                    onChange={e => setNewColName(e.target.value)}
                    onKeyDown={e => {
                      if (e.key === 'Enter') handleAddColumn()
                      if (e.key === 'Escape') { setAddingColumn(false); setNewColName('') }
                    }}
                    placeholder="Nome da coluna..."
                    className="apple-input text-sm"
                  />
                  <div className="flex gap-1.5">
                    <button
                      onClick={handleAddColumn}
                      disabled={addingColSaving || !newColName.trim()}
                      className="apple-btn flex-1 text-xs py-1.5"
                    >
                      {addingColSaving ? 'Criando...' : 'Criar'}
                    </button>
                    <button
                      onClick={() => { setAddingColumn(false); setNewColName('') }}
                      className="apple-btn-ghost text-xs px-3 py-1.5"
                    >
                      Cancelar
                    </button>
                  </div>
                </div>
              </div>
            )}
          </div>
        </DragDropContext>
      </div>

      {selectedTicket && (
        <TicketDetailModal
          ticket={selectedTicket}
          columns={columns}
          onClose={() => { setSelectedTicket(null); onRefresh() }}
          onDeleted={() => { setSelectedTicket(null); onRefresh() }}
          onMoved={(newStatus) => {
            setSelectedTicket(prev => prev ? { ...prev, status: newStatus } : null)
            onRefresh()
          }}
        />
      )}
    </>
  )
})
