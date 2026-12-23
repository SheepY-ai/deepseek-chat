import Markdown from './Markdown'

export interface ChatMessage {
  id?: number
  role: 'user' | 'assistant'
  content: string
  thinking?: string | null
  model?: string
  streaming?: boolean
}

export default function MessageItem({ message }: { message: ChatMessage }) {
  const isUser = message.role === 'user'
  return (
    <div className={`msg ${isUser ? 'msg-user' : 'msg-assistant'}`}>
      <div className="msg-role">{isUser ? '我' : '助手'}</div>
      {!isUser && message.thinking && (
        <details className="msg-thinking" open>
          <summary>深度思考过程</summary>
          <div>{message.thinking}</div>
        </details>
      )}
      <div className="msg-content">
        {isUser ? message.content : <Markdown content={message.content || (message.streaming ? '…' : '')} />}
      </div>
    </div>
  )
}
