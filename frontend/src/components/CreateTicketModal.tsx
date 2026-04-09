import { useState } from 'react'
import axios from 'axios'

interface Props {
  onClose: () => void
  onCreated: () => void
}

export function CreateTicketModal({ onClose, onCreated }: Props) {
  const [channelName, setChannelName] = useState('')
  const [authorName, setAuthorName] = useState('')
  const [messageText, setMessageText] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleCreate() {
    if (!messageText.trim()) {
      setError('A mensagem é obrigatória.')
      return
    }
    setLoading(true)
    setError(null)
    try {
      await axios.post('http://localhost:8000/tickets/manual', {
        channel_name: channelName || 'teste',
        author_name: authorName || 'Usuário Teste',
        message_text: messageText,
      })
      onCreated()
    } catch {
      setError('Erro ao criar card.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      style={{ background: 'rgba(0,0,0,0.35)', backdropFilter: 'blur(6px)', WebkitBackdropFilter: 'blur(6px)' }}
      onClick={onClose}
    >
      <div
        className="glass-strong rounded-3xl w-full max-w-md animate-spring-in overflow-hidden"
        onClick={e => e.stopPropagation()}
      >
        {/* Header */}
        <div className="px-5 pt-5 pb-4 border-b border-black/8 dark:border-white/8 flex items-center justify-between">
          <h3 className="font-semibold text-[#1d1d1f] dark:text-[#f5f5f7] text-base">Criar Card</h3>
          <button
            onClick={onClose}
            className="text-[#8e8e93] hover:text-[#1d1d1f] dark:hover:text-[#f5f5f7] text-xl w-7 h-7 flex items-center justify-center rounded-lg hover:bg-black/8 dark:hover:bg-white/8 transition-colors"
          >
            ×
          </button>
        </div>

        {/* Body */}
        <div className="p-5 space-y-4">
          <div>
            <label className="block text-xs font-medium text-[#8e8e93] mb-1.5">Canal</label>
            <input
              type="text"
              value={channelName}
              onChange={e => setChannelName(e.target.value)}
              placeholder="suporte-n1"
              className="apple-input"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-[#8e8e93] mb-1.5">Autor</label>
            <input
              type="text"
              value={authorName}
              onChange={e => setAuthorName(e.target.value)}
              placeholder="João Silva"
              className="apple-input"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-[#8e8e93] mb-1.5">
              Mensagem <span style={{ color: '#FF3B30' }}>*</span>
            </label>
            <textarea
              value={messageText}
              onChange={e => setMessageText(e.target.value)}
              rows={4}
              placeholder="Olá, preciso de ajuda com..."
              className="apple-input resize-none"
            />
          </div>

          {error && (
            <p
              className="text-sm rounded-xl px-3 py-2"
              style={{ color: '#FF3B30', background: 'rgba(255,59,48,0.08)' }}
            >
              {error}
            </p>
          )}
        </div>

        {/* Footer */}
        <div className="px-5 pb-5 border-t border-black/8 dark:border-white/8 pt-4 flex justify-end gap-2">
          <button onClick={onClose} className="apple-btn-ghost">
            Cancelar
          </button>
          <button
            onClick={handleCreate}
            disabled={loading}
            className="apple-btn"
          >
            {loading ? 'Criando...' : 'Criar Card'}
          </button>
        </div>
      </div>
    </div>
  )
}
