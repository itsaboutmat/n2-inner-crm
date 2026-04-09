import { useEffect, useRef, useState } from 'react'
import { ticketsApi, type Ticket } from '../lib/api'

export function useTickets(pollInterval = 30_000) {
  const [tickets, setTickets] = useState<Ticket[]>([])
  const [loading, setLoading] = useState(true)
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null)

  async function refresh() {
    try {
      const data = await ticketsApi.list()
      setTickets(data)
    } catch {
      // keep stale data on error
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    refresh()
    intervalRef.current = setInterval(refresh, pollInterval)
    return () => {
      if (intervalRef.current) clearInterval(intervalRef.current)
    }
  }, [pollInterval])

  function optimisticUpdate(updater: (prev: Ticket[]) => Ticket[]) {
    setTickets(prev => updater(prev))
  }

  return { tickets, loading, refresh, optimisticUpdate }
}
