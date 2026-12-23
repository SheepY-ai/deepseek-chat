import type { Conversation } from '../api/client'

interface Props {
  conversations: Conversation[]
  activeId: number | null
  onSelect: (id: number) => void
  onNew: () => void
  onRename: (id: number, title: string) => void
  onDelete: (id: number) => void
}

export default function Sidebar({
  conversations,
  activeId,
  onSelect,
  onNew,
  onRename,
  onDelete,
}: Props) {
  const handleRename = (conv: Conversation) => {
    const title = window.prompt('重命名会话', conv.title)
    if (title && title.trim()) onRename(conv.id, title.trim())
  }

  const handleDelete = (conv: Conversation) => {
    if (window.confirm(`确定删除会话「${conv.title}」？`)) onDelete(conv.id)
  }

  return (
    <aside className="sidebar">
      <button className="primary-btn sidebar-new" onClick={onNew}>
        ＋ 新建会话
      </button>
      <div className="conv-list">
        {conversations.map((conv) => (
          <div
            key={conv.id}
            className={`conv-item ${conv.id === activeId ? 'active' : ''}`}
            onClick={() => onSelect(conv.id)}
          >
            <span className="conv-title">{conv.title}</span>
            <span className="conv-actions">
              <button
                type="button"
                title="重命名"
                onClick={(e) => {
                  e.stopPropagation()
                  handleRename(conv)
                }}
              >
                ✎
              </button>
              <button
                type="button"
                title="删除"
                onClick={(e) => {
                  e.stopPropagation()
                  handleDelete(conv)
                }}
              >
                🗑
              </button>
            </span>
          </div>
        ))}
        {conversations.length === 0 && <div className="conv-empty">暂无会话</div>}
      </div>
    </aside>
  )
}
