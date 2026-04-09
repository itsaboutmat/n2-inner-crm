import axios from 'axios'

const api = axios.create({ baseURL: 'http://localhost:8000' })

export interface Column {
  id: number
  key: string
  name: string
  color: string
  position: number
  slack_reaction_enter: string | null
  slack_reaction_leave: string | null
}

export interface Ticket {
  id: number
  slack_channel_id: string
  slack_channel_name: string
  slack_message_ts: string
  author_name: string
  author_avatar: string
  message_text: string
  channel_permalink: string
  status: string
  is_starred: boolean
  column_position: number
  has_new_activity: boolean
  last_reply_ts: string | null
  created_at: string
  updated_at: string
}

export interface StatusLogEntry {
  id: number
  event_type: string
  from_status: string | null
  to_status: string
  changed_by: string
  response_sent: boolean
  response_text: string | null
  media_filename: string | null
  timestamp: string
}

export interface TicketDetail extends Ticket {
  logs: StatusLogEntry[]
}

export interface FileAttachment {
  id: string
  name: string
  mimetype: string
  size: number
  proxy_url: string
}

export interface ThreadMessage {
  ts: string
  author_name: string
  author_avatar: string
  text: string
  is_root: boolean
  files: FileAttachment[]
}

export interface Channel {
  channel_id: string
  channel_name: string
  last_synced_ts: string | null
  last_synced_at: string | null
}

export interface SyncStatus {
  last_synced_at: string | null
  error: string | null
}

export const PROXY_BASE = 'http://localhost:8000'

export const COLOR_PALETTE = [
  '#3b82f6', '#6366f1', '#8b5cf6', '#a855f7',
  '#ec4899', '#f43f5e', '#ef4444', '#f97316',
  '#f59e0b', '#eab308', '#84cc16', '#22c55e',
  '#10b981', '#14b8a6', '#06b6d4', '#64748b',
]

export const columnsApi = {
  list: () => api.get<Column[]>('/columns').then(r => r.data),
  create: (body: { name: string; color: string; slack_reaction_enter?: string | null; slack_reaction_leave?: string | null }) =>
    api.post<Column>('/columns', body).then(r => r.data),
  update: (id: number, body: Partial<{ name: string; color: string; position: number; slack_reaction_enter: string | null; slack_reaction_leave: string | null }>) =>
    api.patch<Column>(`/columns/${id}`, body).then(r => r.data),
  delete: (id: number) => api.delete(`/columns/${id}`).then(r => r.data),
  batchPosition: (items: Array<{ id: number; column_position: number }>) =>
    api.patch('/columns/batch-position', items).then(r => r.data),
}

export const ticketsApi = {
  list: () => api.get<Ticket[]>('/tickets').then(r => r.data),
  get: (id: number) => api.get<TicketDetail>(`/tickets/${id}`).then(r => r.data),
  getThread: (id: number) => api.get<ThreadMessage[]>(`/tickets/${id}/thread`).then(r => r.data),
  quickMove: (id: number, payload: { to_status: string; from_status: string; column_position?: number }) =>
    api.patch(`/tickets/${id}/quick-move`, payload).then(r => r.data),
  confirmMove: (id: number, payload: { from_status: string; to_status: string; moved_at: string }) =>
    api.post(`/tickets/${id}/confirm-move`, payload).then(r => r.data),
  move: (id: number, payload: { to_status: string; send_slack: boolean; response_text?: string; media_filenames?: string[] }) =>
    api.patch(`/tickets/${id}/move`, payload).then(r => r.data),
  star: (id: number, is_starred: boolean) =>
    api.patch(`/tickets/${id}/star`, { is_starred }).then(r => r.data),
  batchPosition: (items: Array<{ id: number; column_position: number }>) =>
    api.patch('/tickets/batch-position', items).then(r => r.data),
  sendSlack: (id: number, payload: { text: string; media_filenames?: string[] }) =>
    api.post(`/tickets/${id}/send-slack`, payload).then(r => r.data),
  delete: (id: number) => api.delete(`/tickets/${id}`).then(r => r.data),
}

export const settingsApi = {
  get: () => api.get<Record<string, string>>('/settings').then(r => r.data),
  set: (key: string, value: string) => api.put('/settings', { key, value }).then(r => r.data),
  listChannels: () => api.get<Channel[]>('/settings/channels').then(r => r.data),
  addChannel: (channel_id: string, channel_name: string) =>
    api.post('/settings/channels', { channel_id, channel_name }).then(r => r.data),
  removeChannel: (channel_id: string) =>
    api.delete(`/settings/channels/${channel_id}`).then(r => r.data),
}

export const slackApi = {
  sync: () => api.post<SyncStatus>('/slack/sync').then(r => r.data),
  syncStatus: () => api.get<SyncStatus>('/slack/sync/status').then(r => r.data),
  upload: (file: File) => {
    const form = new FormData()
    form.append('file', file)
    return api.post<{ filename: string; original_name: string }>('/slack/upload', form).then(r => r.data)
  },
}
