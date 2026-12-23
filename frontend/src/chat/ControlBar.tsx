import type { ModelAlias } from '../api/client'

interface Props {
  model: ModelAlias
  onModelChange: (m: ModelAlias) => void
  enableThinking: boolean
  onThinkingChange: (v: boolean) => void
  enableSearch: boolean
  onSearchChange: (v: boolean) => void
  disabled?: boolean
}

export default function ControlBar({
  model,
  onModelChange,
  enableThinking,
  onThinkingChange,
  enableSearch,
  onSearchChange,
  disabled,
}: Props) {
  return (
    <div className="control-bar">
      <label className="control-item">
        模型
        <select
          value={model}
          disabled={disabled}
          onChange={(e) => onModelChange(e.target.value as ModelAlias)}
        >
          <option value="flash">Flash</option>
          <option value="pro">v4 Pro</option>
        </select>
      </label>
      <label className="control-item">
        <input
          type="checkbox"
          checked={enableThinking}
          disabled={disabled}
          onChange={(e) => onThinkingChange(e.target.checked)}
        />
        深度思考
      </label>
      <label className="control-item">
        <input
          type="checkbox"
          checked={enableSearch}
          disabled={disabled}
          onChange={(e) => onSearchChange(e.target.checked)}
        />
        联网搜索
      </label>
    </div>
  )
}
