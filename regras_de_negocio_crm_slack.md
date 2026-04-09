# CRM Pessoal com Integração Slack — Regras de Negócio Completas

## 1. Visão Geral

Sistema web pessoal (single-user) estilo CRM Kanban para gerenciamento de tickets de Customer Success. O sistema integra com o Slack da empresa para capturar mensagens de canais específicos, transformá-las em cards de ticket, e permitir atuação e finalização diretamente pelo CRM, com respostas enviadas de volta ao Slack como se fossem postadas pelo próprio usuário.

## 2. Contexto Operacional

- **Usuário**: único, analista N2 de CS
- **Problema**: mensagens nos canais do Slack que representam tickets se perdem quando a demanda aumenta. Não há organização ou rastreabilidade
- **Solução**: CRM Kanban pessoal que centraliza todos os tickets, permite gestão por status, e automatiza a resposta de volta ao Slack

## 3. Stack Técnica

- **Backend**: FastAPI (Python)
- **Banco de dados**: SQLite (MVP, migrável depois)
- **Frontend**: React com shadcn/ui e Tailwind CSS
- **Integração**: Slack API com User OAuth Token (não bot token)
- **Sync**: Polling periódico configurável + sincronização manual sob demanda

## 4. Integração Slack

### 4.1 Autenticação

- O sistema utiliza um **Slack App** com OAuth User Token
- O User Token permite que todas as ações (postar mensagem, reagir) apareçam como o perfil do próprio usuário, não como bot
- **Pré-requisito externo**: o admin do workspace precisa aprovar a instalação do Slack App. O sistema deve funcionar completamente sem Slack (CRM offline) e ativar a integração quando o token for configurado

### 4.2 Scopes OAuth Necessários

- `channels:history` — ler mensagens dos canais
- `channels:read` — listar canais
- `chat:write` — postar mensagens em threads
- `reactions:write` — adicionar reações (emoji)
- `files:write` — upload de mídias (imagem/PDF)
- `files:read` — leitura de arquivos se necessário

### 4.3 Canais Monitorados

- O usuário configura quais canais monitorar (inicialmente ~6 canais)
- A lista de canais deve ser editável na interface (adicionar/remover)
- Cada canal tem seu próprio cursor de sincronização (timestamp da última mensagem processada)

### 4.4 Polling e Sincronização

- **Polling periódico**: intervalo configurável pelo usuário (ex: a cada 1, 5, 10, 30 minutos)
- **Sincronização manual**: botão na interface que força sync imediato
- **Persistência de estado**: o sistema armazena o `oldest` timestamp por canal no banco de dados
- **Recuperação pós-offline**: ao retomar, o sistema busca todas as mensagens desde o último timestamp salvo por canal, evitando perda de tickets e duplicidade
- **Controle de duplicidade**: antes de criar um card, verificar se já existe card com o mesmo `channel_id` + `message_ts` (identificador único de mensagem no Slack)

### 4.5 Filtragem de Mensagens

- **Apenas mensagens raiz** do canal viram tickets. Respostas dentro de threads são ignoradas na criação de cards
- **Apenas mensagens humanas**: filtrar por `subtype: null`. Mensagens de bot, notificações de sistema, join/leave, pins, etc. são descartadas
- Toda mensagem que passar nos filtros acima vira um card automaticamente

## 5. Card (Ticket)

### 5.1 Dados do Card

| Campo | Origem | Descrição |
|---|---|---|
| `id` | Sistema | Identificador único interno (auto-increment ou UUID) |
| `slack_channel_id` | Slack | ID do canal de origem |
| `slack_channel_name` | Slack | Nome legível do canal |
| `slack_message_ts` | Slack | Timestamp da mensagem original (identificador único no Slack) |
| `slack_thread_ts` | Slack | Igual ao `message_ts` para mensagens raiz (usado para postar na thread) |
| `author_name` | Slack | Nome do N1 que postou a mensagem |
| `author_avatar` | Slack | URL do avatar do autor (para exibição no card) |
| `message_text` | Slack | Texto completo da mensagem original |
| `channel_permalink` | Slack | Link direto para a mensagem no Slack |
| `status` | Sistema | Status atual do card (ver seção 6) |
| `created_at` | Sistema | Data/hora de criação do card (= timestamp da mensagem no Slack) |
| `updated_at` | Sistema | Data/hora da última atualização |
| `status_log` | Sistema | Array de movimentações (ver seção 5.2) |

### 5.2 Log de Movimentações

Toda mudança de status gera uma entrada no log:

```json
{
  "from_status": "aberto",
  "to_status": "aguardando_time_tecnico",
  "timestamp": "2026-04-08T14:32:00Z",
  "response_sent": true,
  "response_text": "Texto enviado na thread, se houver"
}
```

O log é append-only, nunca editado ou deletado. Serve como auditoria completa do ciclo de vida do ticket.

## 6. Kanban — Status e Colunas

### 6.1 Colunas (nesta ordem)

1. **Aberto** — ticket recém-criado, aguardando atuação do N2
2. **Aguardando Time Técnico** — encaminhado para time técnico interno
3. **Aguardando Resposta Inter Departamento** — depende de outro departamento
4. **Aguardando Retorno Parceiro Terceiro** — depende de resposta de parceiro externo
5. **Descartado** — ticket descartado (ver regras especiais em 6.3)
6. **Finalizado** — ticket resolvido e encerrado (ver regras especiais em 6.2)

### 6.2 Regras de Movimentação Padrão (colunas 1 a 4)

- O usuário arrasta o card entre colunas manualmente
- Movimentação livre entre as colunas 1 a 4 (qualquer direção)
- A cada movimentação, aparece um **modal de confirmação** com:
  - **Checkbox**: "Enviar resposta no Slack"
  - Se marcado: campo de texto (obrigatório) + upload opcional de mídia (imagem JPG/PNG ou PDF)
  - Se desmarcado: movimentação silenciosa, apenas interno
- Se o checkbox estiver marcado, o sistema:
  1. Posta a mensagem de texto na **thread da mensagem original** no Slack (usando `thread_ts`)
  2. Envia mídias anexadas, se houver (upload via `files.upload` vinculado à thread)
  3. Registra no log de movimentações

### 6.3 Regras para "Finalizado"

- Ao mover para Finalizado, o modal exige:
  - **Texto de resposta**: obrigatório
  - **Upload de mídia**: opcional (imagem JPG/PNG ou PDF)
  - **Confirmação explícita**: botão "Confirmar e Enviar" (única confirmação para mensagem + reação)
- Ao confirmar, o sistema executa na ordem:
  1. Posta a mensagem na thread original no Slack
  2. Envia mídias anexadas, se houver
  3. Adiciona **reação ✅** (`white_check_mark`) na mensagem original do canal
  4. Atualiza status do card e registra no log
- Se qualquer etapa falhar, o sistema deve informar qual falhou e permitir retry. Não deve completar parcialmente sem avisar

### 6.4 Regras para "Descartado"

- Ao mover para Descartado, o modal exige:
  - **Texto de resposta**: **obrigatório** (não tem checkbox, sempre envia)
  - **Upload de mídia**: opcional (imagem JPG/PNG ou PDF)
  - **Confirmação explícita**: botão "Confirmar e Descartar"
- Ao confirmar, o sistema executa na ordem:
  1. Posta a mensagem na thread original no Slack
  2. Envia mídias anexadas, se houver
  3. Adiciona **reação ❌** (`x`) na mensagem original do canal
  4. Atualiza status do card e registra no log
- **Descartado é reversível**: o card pode ser movido de volta para qualquer outro status. Ao reverter, seguem as regras normais de movimentação (seção 6.2 — checkbox opcional)

## 7. Interface — Requisitos do Frontend

### 7.1 Kanban Board

- Visualização principal do sistema
- 6 colunas com os status definidos
- Cards arrastáveis entre colunas (drag-and-drop)
- Cada card exibe: nome do autor, avatar, trecho da mensagem (truncado), nome do canal, data de abertura, status atual
- Clicar no card abre detalhe completo: mensagem integral, log de movimentações com datas, link para a mensagem no Slack

### 7.2 Modal de Movimentação

- Aparece ao soltar card em nova coluna
- Mostra: status de origem → status de destino
- Checkbox "Enviar resposta no Slack" (exceto para Finalizado e Descartado, onde envio é obrigatório)
- Campo de texto (textarea, multi-linha)
- Botão de upload de arquivo (aceita: jpg, jpeg, png, pdf)
- Botão de confirmação
- Botão de cancelar (card volta à coluna original)

### 7.3 Configurações

- Lista de canais monitorados (adicionar/remover por nome ou ID)
- Intervalo de polling (dropdown ou input numérico, em minutos)
- Configuração do Slack Token (campo protegido, salvo no backend)
- Botão de sincronização manual

### 7.4 Indicadores Visuais

- Badge de contagem de cards por coluna
- Indicador de última sincronização bem-sucedida (timestamp)
- Indicador visual de cards antigos sem movimentação (aging) — ex: borda amarela após X horas, vermelha após Y horas. Os thresholds devem ser configuráveis

## 8. Upload de Mídia

- Formatos aceitos: JPG, JPEG, PNG, PDF
- Fluxo: o usuário faz upload no modal do CRM → backend armazena temporariamente → ao confirmar envio, backend faz upload para o Slack via `files.upload` com parâmetro `thread_ts` para vincular à thread correta
- Limite de tamanho: respeitar o limite do plano Slack do workspace (normalmente 1GB por arquivo no plano Business+, validar na configuração)
- Após envio confirmado ao Slack, o arquivo temporário local pode ser descartado

## 9. Banco de Dados — Modelo Simplificado

### Tabela: `tickets`

- `id` (PK)
- `slack_channel_id` (string)
- `slack_channel_name` (string)
- `slack_message_ts` (string, unique com channel_id)
- `author_name` (string)
- `author_avatar` (string, URL)
- `message_text` (text)
- `channel_permalink` (string)
- `status` (string, enum dos 6 status)
- `created_at` (datetime)
- `updated_at` (datetime)

### Tabela: `status_log`

- `id` (PK)
- `ticket_id` (FK → tickets)
- `from_status` (string)
- `to_status` (string)
- `response_sent` (boolean)
- `response_text` (text, nullable)
- `media_filename` (string, nullable)
- `timestamp` (datetime)

### Tabela: `sync_cursors`

- `channel_id` (PK)
- `channel_name` (string)
- `last_synced_ts` (string, Slack timestamp format)
- `last_synced_at` (datetime)

### Tabela: `settings`

- `key` (PK, string)
- `value` (text)
- Usado para: `slack_token`, `polling_interval`, `aging_threshold_warning`, `aging_threshold_critical`

## 10. Tratamento de Erros

- **Falha no polling**: logar erro, manter último cursor, tentar novamente no próximo ciclo. Exibir indicador visual de erro de sync na interface
- **Falha no envio de resposta ao Slack**: não completar a movimentação de status. Exibir erro detalhado e permitir retry manual
- **Token inválido/expirado**: exibir alerta claro na interface pedindo reconfiguração
- **Canal removido/inacessível**: marcar canal como inativo, não travar o polling dos demais canais

## 11. Segurança

- O Slack User Token deve ser armazenado de forma segura (não em plaintext no frontend)
- O sistema é single-user, não precisa de autenticação de login no MVP, mas o backend não deve expor o token via API
- Recomendação para fase futura: adicionar autenticação básica (senha simples) para proteger acesso ao CRM

## 12. Fora de Escopo (MVP)

- Notificações push/email
- Múltiplos usuários
- Dashboard com métricas/relatórios
- Busca full-text nos tickets
- Integração com outros sistemas além do Slack
- Templates de resposta pré-definidos
- Vídeo como mídia
