// 后端接口封装：token 本地存储，fetch 封装，SSE 流式解析。

export interface User {
  id: number
  username: string
  created_at: string
}

export interface TokenResponse {
  access_token: string
  token_type: string
  user: User
}

export interface Conversation {
  id: number
  title: string
  created_at: string
  updated_at: string
}

export interface Message {
  id: number
  conversation_id: number
  role: 'user' | 'assistant'
  content: string
  thinking: string | null
  model: string
  enable_search: boolean
  enable_thinking: boolean
  created_at: string
}

export type ModelAlias = 'flash' | 'pro'

export interface ChatPayload {
  conversation_id: number
  message: string
  model: ModelAlias
  enable_thinking: boolean
  enable_search: boolean
}

const TOKEN_KEY = 'chat_token'

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token: string) {
  localStorage.setItem(TOKEN_KEY, token)
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY)
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string>),
  }
  const token = getToken()
  if (token) headers['Authorization'] = `Bearer ${token}`

  const resp = await fetch(path, { ...options, headers })
  if (resp.status === 401) {
    clearToken()
    throw new Error('未登录或登录已过期')
  }
  if (!resp.ok) {
    let detail = `请求失败 ${resp.status}`
    try {
      const err = await resp.json()
      detail = err.detail ?? detail
    } catch {
      // 忽略非 JSON 错误体
    }
    throw new Error(detail)
  }
  return resp.json() as Promise<T>
}

export const api = {
  register(username: string, password: string) {
    return request<TokenResponse>('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    })
  },
  login(username: string, password: string) {
    return request<TokenResponse>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    })
  },
  listConversations() {
    return request<Conversation[]>('/api/conversations')
  },
  createConversation(title?: string) {
    return request<Conversation>('/api/conversations', {
      method: 'POST',
      body: JSON.stringify({ title }),
    })
  },
  renameConversation(id: number, title: string) {
    return request<Conversation>(`/api/conversations/${id}`, {
      method: 'PATCH',
      body: JSON.stringify({ title }),
    })
  },
  deleteConversation(id: number) {
    return request<void>(`/api/conversations/${id}`, { method: 'DELETE' })
  },
  listMessages(conversationId: number) {
    return request<Message[]>(`/api/conversations/${conversationId}/messages`)
  },
}

// SSE 流式对话：POST + ReadableStream 解析 event/data 帧。
export async function streamChat(
  payload: ChatPayload,
  handlers: {
    onDelta: (content: string) => void
    onThinking: (content: string) => void
    onDone: (content: string) => void
    onError: (detail: string) => void
  },
): Promise<void> {
  const token = getToken()
  const resp = await fetch('/api/chat/stream', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token ?? ''}`,
    },
    body: JSON.stringify(payload),
  })

  if (!resp.ok || !resp.body) {
    handlers.onError(`请求失败 ${resp.status}`)
    return
  }

  const reader = resp.body.getReader()
  const decoder = new TextDecoder('utf-8')
  let buffer = ''
  let currentEvent = 'message'

  const flushFrame = (frame: string) => {
    const lines = frame.split('\n')
    for (const line of lines) {
      if (line.startsWith('event:')) {
        currentEvent = line.slice(6).trim()
      } else if (line.startsWith('data:')) {
        const raw = line.slice(5).trim()
        if (!raw) continue
        let data: any = {}
        try {
          data = JSON.parse(raw)
        } catch {
          return
        }
        if (currentEvent === 'delta') handlers.onDelta(data.content ?? '')
        else if (currentEvent === 'thinking') handlers.onThinking(data.content ?? '')
        else if (currentEvent === 'done') handlers.onDone(data.content ?? '')
        else if (currentEvent === 'error') handlers.onError(data.detail ?? '未知错误')
      }
    }
  }

  for (;;) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    // SSE 帧以空行分隔
    let idx
    while ((idx = buffer.indexOf('\n\n')) >= 0) {
      const frame = buffer.slice(0, idx)
      buffer = buffer.slice(idx + 2)
      flushFrame(frame)
      currentEvent = 'message'
    }
  }
}
