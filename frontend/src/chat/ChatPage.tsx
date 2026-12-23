import { useCallback, useEffect, useRef, useState } from 'react'
import {
  api,
  streamChat,
  type Conversation,
  type Message,
  type ModelAlias,
} from '../api/client'
import Sidebar from './Sidebar'
import ControlBar from './ControlBar'
import MessageItem, { type ChatMessage } from './MessageItem'

interface Props {
  onLogout: () => void
}

export default function ChatPage({ onLogout }: Props) {
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [activeId, setActiveId] = useState<number | null>(null)
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [input, setInput] = useState('')
  const [model, setModel] = useState<ModelAlias>('flash')
  const [enableThinking, setEnableThinking] = useState(false)
  const [enableSearch, setEnableSearch] = useState(false)
  const [streaming, setStreaming] = useState(false)
  const [error, setError] = useState('')
  const listRef = useRef<HTMLDivElement>(null)

  const refreshConversations = useCallback(async () => {
    const list = await api.listConversations()
    setConversations(list)
  }, [])

  useEffect(() => {
    refreshConversations().catch((e) => setError(e.message))
  }, [refreshConversations])

  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight })
  }, [messages])

  const loadMessages = useCallback(async (conversationId: number) => {
    const history: Message[] = await api.listMessages(conversationId)
    setMessages(
      history.map((m) => ({
        id: m.id,
        role: m.role,
        content: m.content,
        thinking: m.thinking,
        model: m.model,
      })),
    )
  }, [])

  const handleSelect = async (id: number) => {
    if (streaming) return
    setActiveId(id)
    setError('')
    await loadMessages(id)
  }

  const handleNew = async () => {
    if (streaming) return
    const conv = await api.createConversation()
    await refreshConversations()
    setActiveId(conv.id)
    setMessages([])
  }

  const handleRename = async (id: number, title: string) => {
    await api.renameConversation(id, title)
    await refreshConversations()
  }

  const handleDelete = async (id: number) => {
    await api.deleteConversation(id)
    if (activeId === id) {
      setActiveId(null)
      setMessages([])
    }
    await refreshConversations()
  }

  const patchLastAssistant = (patch: Partial<ChatMessage>) => {
    setMessages((prev) => {
      const next = [...prev]
      const last = next[next.length - 1]
      if (last && last.role === 'assistant') {
        next[next.length - 1] = { ...last, ...patch }
      }
      return next
    })
  }

  const send = async () => {
    const text = input.trim()
    if (!text || streaming) return

    let conversationId = activeId
    if (conversationId == null) {
      const conv = await api.createConversation()
      conversationId = conv.id
      setActiveId(conv.id)
      await refreshConversations()
    }

    const userMsg: ChatMessage = { role: 'user', content: text }
    const assistantMsg: ChatMessage = {
      role: 'assistant',
      content: '',
      thinking: '',
      streaming: true,
    }
    setMessages((prev) => [...prev, userMsg, assistantMsg])
    setInput('')
    setStreaming(true)
    setError('')

    const onDelta = (content: string) => {
      setMessages((prev) => {
        const next = [...prev]
        const last = next[next.length - 1]
        if (last && last.role === 'assistant') {
          next[next.length - 1] = { ...last, content: last.content + content }
        }
        return next
      })
    }
    const onThinking = (content: string) => {
      setMessages((prev) => {
        const next = [...prev]
        const last = next[next.length - 1]
        if (last && last.role === 'assistant') {
          next[next.length - 1] = {
            ...last,
            thinking: (last.thinking ?? '') + content,
          }
        }
        return next
      })
    }

    try {
      await streamChat(
        {
          conversation_id: conversationId,
          message: text,
          model,
          enable_thinking: enableThinking,
          enable_search: enableSearch,
        },
        {
          onDelta,
          onThinking,
          onDone: () => patchLastAssistant({ streaming: false }),
          onError: (detail) => {
            setError(detail)
            patchLastAssistant({ streaming: false })
          },
        },
      )
      await refreshConversations()
    } catch (e) {
      setError(e instanceof Error ? e.message : '发送失败')
      patchLastAssistant({ streaming: false })
    } finally {
      setStreaming(false)
    }
  }

  return (
    <div className="chat-layout">
      <Sidebar
        conversations={conversations}
        activeId={activeId}
        onSelect={handleSelect}
        onNew={handleNew}
        onRename={handleRename}
        onDelete={handleDelete}
      />
      <main className="chat-main">
        <header className="chat-header">
          <ControlBar
            model={model}
            onModelChange={setModel}
            enableThinking={enableThinking}
            onThinkingChange={setEnableThinking}
            enableSearch={enableSearch}
            onSearchChange={setEnableSearch}
            disabled={streaming}
          />
          <button className="ghost-btn" onClick={onLogout}>
            退出登录
          </button>
        </header>

        <div className="msg-list" ref={listRef}>
          {messages.length === 0 && <div className="msg-empty">开始新的对话</div>}
          {messages.map((m, i) => (
            <MessageItem key={i} message={m} />
          ))}
        </div>

        {error && <div className="chat-error">{error}</div>}

        <div className="input-area">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault()
                send()
              }
            }}
            placeholder="输入消息，回车发送，Shift+回车换行"
            rows={3}
          />
          <button className="primary-btn" onClick={send} disabled={streaming}>
            {streaming ? '生成中…' : '发送'}
          </button>
        </div>
      </main>
    </div>
  )
}
