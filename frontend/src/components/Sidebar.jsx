
import { Plus, Trash2, MessageSquare } from 'lucide-react'
import '../styles/Sidebar.css'

function Sidebar({ conversations, currentConversation, onSelectConversation, onNewConversation, onDeleteConversation }) {
  return (
    <div className="sidebar">
      <div className="sidebar-header">
        <h1>Flying Venture System</h1>
        <button className="new-chat-btn" onClick={onNewConversation}>
          <Plus size={20} />
          New Chat
        </button>
      </div>

      <div className="conversations-list">
        {conversations.map((conv) => (
          <div
            key={conv.id}
            className={`conversation-item ${currentConversation?.id === conv.id ? 'active' : ''}`}
            onClick={() => onSelectConversation(conv)}
          >
            <MessageSquare size={18} />
            <span className="conversation-title">{conv.title}</span>
            <button
              className="delete-btn"
              onClick={(e) => {
                e.stopPropagation()
                onDeleteConversation(conv.id)
              }}
            >
              <Trash2 size={16} />
            </button>
          </div>
        ))}
      </div>

      <div className="sidebar-footer">
        <p>Flying Venture System v1.0</p>
      </div>
    </div>
  )
}

export default Sidebar
