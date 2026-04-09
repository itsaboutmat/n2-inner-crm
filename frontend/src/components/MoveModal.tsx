import { useRef, useState } from 'react'
import { STATUS_LABELS, slackApi, ticketsApi, type Ticket } from '../lib/api'

interface Props {
  ticket: Ticket
  toStatus: string
  onConfirm: () => void
  onCancel: () => void
}

const TERMINAL_STATUSES = ['finalizado', 'descartado']

interface UploadedFile {
  file: File
  filename?: string
  uploading: boolean
  error?: string
}

export function MoveModal({ ticket, toStatus, onConfirm, onCancel }: Props) {
  const isTerminal = TERMINAL_STATUSES.includes(toStatus)
  const [sendSlack, setSendSlack] = useState(isTerminal)
  const [responseText, setResponseText] = useState('')
  const [uploadedFiles, setUploadedFiles] = useState<UploadedFile[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const fileRef = useRef<HTMLInputElement>(null)

  const fromLabel = STATUS_LABELS[ticket.status] ?? ticket.status
  const toLabel = STATUS_LABELS[toStatus] ?? toStatus

  const confirmLabel =
    toStatus === 'finalizado'
      ? 'Confirmar e Enviar'
      : toStatus === 'descartado'
      ? 'Confirmar e Descartar'
      : 'Confirmar'

  async function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const chosen = Array.from(e.target.files ?? [])
    if (!chosen.length) return
    e.target.value = ''

    const newEntries: UploadedFile[] = chosen.map(f => ({ file: f, uploading: true }))
    setUploadedFiles(prev => [...prev, ...newEntries])

    for (let i = 0; i < chosen.length; i++) {
      const file = chosen[i]
      try {
        const result = await slackApi.upload(file)
        setUploadedFiles(prev =>
          prev.map(u => u.file === file ? { ...u, uploading: false, filename: result.filename } : u)
        )
      } catch {
        setUploadedFiles(prev =>
          prev.map(u => u.file === file ? { ...u, uploading: false, error: 'Falha no upload' } : u)
        )
      }
    }
  }

  function removeFile(index: number) {
    setUploadedFiles(prev => prev.filter((_, i) => i !== index))
  }

  async function handleConfirm() {
    if (sendSlack && !responseText.trim()) {
      setError('O texto de resposta é obrigatório para envio ao Slack.')
      return
    }
    if (uploadedFiles.some(f => f.uploading)) {
      setError('Aguarde o upload dos arquivos terminar.')
      return
    }
    setLoading(true)
    setError(null)
    try {
      const mediaFilenames = uploadedFiles
        .filter(f => f.filename && !f.error)
        .map(f => f.filename!)

      await ticketsApi.move(ticket.id, {
        to_status: toStatus,
        send_slack: sendSlack,
        response_text: sendSlack ? responseText : undefined,
        media_filenames: sendSlack ? mediaFilenames : [],
      })
      onConfirm()
    } catch (e: unknown) {
      const msg = (e as { response?: { data?: { detail?: string } } })?.response?.data?.detail
      setError(msg ?? 'Erro ao mover ticket. Tente novamente.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      style={{ background: 'rgba(0,0,0,0.35)', backdropFilter: 'blur(6px)', WebkitBackdropFilter: 'blur(6px)' }}
      onClick={onCancel}
    >
      <div
        className="glass-strong rounded-3xl w-full max-w-lg animate-spring-in overflow-hidden"
        onClick={e => e.stopPropagation()}
      >
        {/* Header */}
        <div className="px-5 pt-5 pb-4 border-b border-black/8 dark:border-white/8">
          <h3 className="font-semibold text-[#1d1d1f] dark:text-[#f5f5f7] text-base">Mover Ticket</h3>
          <p className="text-sm text-[#8e8e93] mt-1">
            <span className="font-medium text-[#1d1d1f] dark:text-[#f5f5f7]">{fromLabel}</span>
            <span className="mx-2 text-[#aeaeb2]">→</span>
            <span className="font-medium text-[#1d1d1f] dark:text-[#f5f5f7]">{toLabel}</span>
          </p>
        </div>

        {/* Body */}
        <div className="p-5 space-y-4">
          {!isTerminal && (
            <label className="flex items-center gap-3 cursor-pointer">
              <input
                type="checkbox"
                checked={sendSlack}
                onChange={e => setSendSlack(e.target.checked)}
                className="w-4 h-4 rounded"
                style={{ accentColor: '#007AFF' }}
              />
              <span className="text-sm text-[#1d1d1f] dark:text-[#f5f5f7]">Enviar resposta no Slack</span>
            </label>
          )}

          {sendSlack && (
            <>
              <div>
                <label className="block text-xs font-medium text-[#8e8e93] mb-1.5">
                  Mensagem {isTerminal ? '(obrigatória)' : ''}
                </label>
                <textarea
                  value={responseText}
                  onChange={e => setResponseText(e.target.value)}
                  rows={4}
                  className="apple-input resize-none"
                  placeholder="Digite a resposta para enviar na thread..."
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-[#8e8e93] mb-2">
                  Anexos (opcional — imagens, vídeos, PDF)
                </label>

                {uploadedFiles.length > 0 && (
                  <ul className="space-y-1.5 mb-2">
                    {uploadedFiles.map((uf, i) => (
                      <li
                        key={i}
                        className="flex items-center gap-2 rounded-xl px-3 py-1.5"
                        style={{ background: 'rgba(0,0,0,0.05)' }}
                      >
                        <span className="text-base leading-none">
                          {uf.file.type.startsWith('image/') ? '🖼' :
                           uf.file.type.startsWith('video/') ? '🎬' : '📄'}
                        </span>
                        <span className="text-xs text-[#1d1d1f] dark:text-[#f5f5f7] truncate flex-1 min-w-0">
                          {uf.file.name}
                        </span>
                        {uf.uploading && <span className="text-xs text-[#8e8e93] flex-shrink-0">Enviando...</span>}
                        {uf.error && <span className="text-xs flex-shrink-0" style={{ color: '#FF3B30' }}>{uf.error}</span>}
                        {!uf.uploading && !uf.error && <span className="text-xs flex-shrink-0" style={{ color: '#34C759' }}>✓</span>}
                        <button
                          type="button"
                          onClick={() => removeFile(i)}
                          className="flex-shrink-0 w-5 h-5 rounded-full flex items-center justify-center text-[#aeaeb2] hover:text-[#FF3B30] transition-colors text-xs font-bold"
                          title="Remover arquivo"
                        >
                          ✕
                        </button>
                      </li>
                    ))}
                  </ul>
                )}

                <button
                  type="button"
                  onClick={() => fileRef.current?.click()}
                  className="text-xs hover:underline"
                  style={{ color: '#007AFF' }}
                >
                  + Adicionar arquivo
                </button>
                <input ref={fileRef} type="file" multiple accept="image/*,video/*,.pdf" onChange={handleFileChange} className="hidden" />
              </div>
            </>
          )}

          {error && (
            <p className="text-sm rounded-xl px-3 py-2" style={{ color: '#FF3B30', background: 'rgba(255,59,48,0.08)' }}>
              {error}
            </p>
          )}
        </div>

        {/* Footer */}
        <div className="px-5 pb-5 border-t border-black/8 dark:border-white/8 pt-4 flex justify-end gap-2">
          <button onClick={onCancel} disabled={loading} className="apple-btn-ghost">
            Cancelar
          </button>
          <button
            onClick={handleConfirm}
            disabled={loading || uploadedFiles.some(f => f.uploading)}
            className="apple-btn"
          >
            {loading ? 'Enviando...' : confirmLabel}
          </button>
        </div>
      </div>
    </div>
  )
}
