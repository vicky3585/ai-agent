
import { useState, useEffect } from 'react'
import { MessageSquare, Plus, MoreHorizontal, Trash2, Code, Bot } from 'lucide-react'
import { conversationsAPI } from '../services/api'
import '../styles/Sidebar.css'

function Sidebar({ currentView, onViewChange }) {
  const [conversations, setConversations] = useState([])
  const [currentConversation, setCurrentConversation] = useState(null)
  const [loading, setLoading] = useState(false)
  const [showMore, setShowMore] = useState(null)

  useEffect(() => {
    if (currentView === 'chat') {
      loadConversations()
    }
  }, [currentView])

  const loadConversations = async () => {
    setLoading(true)
    try {
      const data = await conversationsAPI.getAll()
      setConversations(data)
      
      if (data.length === 0) {
        await createNewConversation()
      } else {
        setCurrentConversation(data[0])
      }
    } catch (error) {
      console.error('Failed to load conversations:', error)
    } finally {
      setLoading(false)
    }
  }

  const createNewConversation = async () => {
    try {
      const newConv = await conversationsAPI.create({ title: 'New Conversation' })
      setConversations([newConv, ...conversations])
      setCurrentConversation(newConv)
    } catch (error) {
      console.error('Failed to create conversation:', error)
    }
  }

  const deleteConversation = async (id) => {
    try {
      await conversationsAPI.delete(id)
      const updatedConvs = conversations.filter(c => c.id !== id)
      setConversations(updatedConvs)
      
      if (currentConversation?.id === id) {
        if (updatedConvs.length > 0) {
          setCurrentConversation(updatedConvs[0])
        } else {
          await createNewConversation()
        }
      }
    } catch (error) {
      console.error('Failed to delete conversation:', error)
    }
  }

  const handleMoreClick = (e, conversationId) => {
    e.stopPropagation()
    setShowMore(showMore === conversationId ? null : conversationId)
  }

  const handleDelete = (e, conversationId) => {
    e.stopPropagation()
    deleteConversation(conversationId)
    setShowMore(null)
  }

  return (
    <div className="sidebar">
      <div className="sidebar-header">
        <h1>FVS-Agent</h1>
        <div className="view-switcher">
          <button
            className={`view-btn ${currentView === 'ide' ? 'active' : ''}`}
            onClick={() => onViewChange('ide')}
            title="IDE Mode"
          >
            <Code size={16} />
          </button>
          <button
            className={`view-btn ${currentView === 'chat' ? 'active' : ''}`}
            onClick={() => onViewChange('chat')}
            title="Chat Mode"
          >
            <Bot size={16} />
          </button>
        </div>
      </div>
      
      {currentView === 'ide' ? (
        <div className="ide-info">
          <div className="info-section">
            <h3>Mini-IDE Interface</h3>
            <p>Transform your ideas into code with AI assistance</p>
            
            <div className="feature-list">
              <div className="feature-item">
                <Code size={14} />
                <span>Real-time coding</span>
              </div>
              <div className="feature-item">
                <MessageSquare size={14} />
                <span>Streaming logs</span>
              </div>
              <div className="feature-item">
                <Bot size={14} />
                <span>AI execution</span>
              </div>
            </div>
          </div>
        </div>
      ) : (
        <div className="conversations">
          <div className="conversations-header">
            <span>Conversations</span>
            <button onClick={createNewConversation} className="new-chat-btn">
              <Plus size={16} />
            </button>
          </div>
          
          {loading ? (
            <div className="loading-conversations">Loading...</div>
          ) : (
            conversations.map((conv) => (
              <div
                key={conv.id}
                className={`conversation-item ${currentConversation?.id === conv.id ? 'active' : ''}`}
                onClick={() => setCurrentConversation(conv)}
              >
                <MessageSquare size={16} />
                <span className="conversation-title">{conv.title}</span>
                <button
                  className="more-btn"
                  onClick={(e) => handleMoreClick(e, conv.id)}
                >
                  <MoreHorizontal size={16} />
                </button>
                
                {showMore === conv.id && (
                  <div className="more-menu">
                    <button
                      onClick={(e) => handleDelete(e, conv.id)}
                      className="delete-btn"
                    >
                      <Trash2 size={14} />
                      Delete
                    </button>
                  </div>
                )}
              </div>
            ))
          )}
        </div>
      )}
      
      <div className="sidebar-footer">
        <p>Flying Venture System v1.0</p>
      </div>
    </div>
  )
}

export default Sidebar
