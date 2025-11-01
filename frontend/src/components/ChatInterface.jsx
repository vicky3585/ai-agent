
import { useState, useEffect, useRef } from 'react'
import { Send, Bot, User, Loader, Wrench } from 'lucide-react'
import { chatAPI, conversationsAPI } from '../services/api'
import '../styles/ChatInterface.css'

function ChatInterface({ conversation, onUpdateTitle }) {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const messagesEndRef = useRef(null)

  useEffect(() => {
    if (conversation) {
      loadMessages()
    }
  }, [conversation])

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  const loadMessages = async () => {
    try {
      const data = await conversationsAPI.getById(conversation.id)
      setMessages(data.messages || [])
    } catch (error) {
      console.error('Failed to load messages:', error)
    }
  }

  const handleSendMessage = async (e) => {
    e.preventDefault()
    if (!input.trim() || loading) return

    const userMessage = input.trim()
    setInput('')
    setLoading(true)

    // Add user message to UI immediately
    const tempUserMsg = {
      role: 'user',
      content: userMessage,
      created_at: new Date().toISOString(),
    }
    setMessages([...messages, tempUserMsg])

    try {
      const response = await chatAPI.sendMessage(conversation.id, userMessage)
      
      // If it's the first message, update conversation title
      if (messages.length === 0) {
        const title = userMessage.substring(0, 50) + (userMessage.length > 50 ? '...' : '')
        onUpdateTitle(conversation.id, title)
      }

      // Reload messages to get the complete conversation
      await loadMessages()
    } catch (error) {
      console.error('Failed to send message:', error)
      // Remove temporary message on error
      setMessages(messages)
    } finally {
      setLoading(false)
    }
  }

  const renderMessage = (message, index) => {
    const isUser = message.role === 'user'
    const isSystem = message.role === 'system'
    const isTool = message.role === 'tool'

    if (isTool) {
      return (
        <div key={index} className="message tool-message">
          <div className="message-icon">
            <Wrench size={20} />
          </div>
          <div className="message-content">
            <div className="tool-name">{message.name}</div>
            <pre className="tool-output">{message.content}</pre>
          </div>
        </div>
      )
    }

    return (
      <div key={index} className={`message ${isUser ? 'user-message' : 'assistant-message'}`}>
        <div className="message-icon">
          {isUser ? <User size={20} /> : <Bot size={20} />}
        </div>
        <div className="message-content">
          <p>{message.content}</p>
        </div>
      </div>
    )
  }

  if (!conversation) {
    return (
      <div className="chat-interface">
        <div className="empty-state">
          <Bot size={64} />
          <h2>Welcome to FVS-Agent</h2>
          <p>Start a new conversation to begin</p>
        </div>
      </div>
    )
  }

  return (
    <div className="chat-interface">
      <div className="chat-header">
        <h2>{conversation.title}</h2>
      </div>

      <div className="messages-container">
        {messages.length === 0 ? (
          <div className="empty-state">
            <Bot size={48} />
            <h3>Start a conversation</h3>
            <p>I'm FVS-Agent, Flying Venture System's autonomous AI coding assistant with access to tools. I can help you with file operations, run Python code, and search the web.</p>
          </div>
        ) : (
          <>
            {messages.map((msg, idx) => renderMessage(msg, idx))}
            {loading && (
              <div className="message assistant-message loading-message">
                <div className="message-icon">
                  <Loader size={20} className="spinner" />
                </div>
                <div className="message-content">
                  <p>Thinking...</p>
                </div>
              </div>
            )}
          </>
        )}
        <div ref={messagesEndRef} />
      </div>

      <form className="input-form" onSubmit={handleSendMessage}>
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Type your message..."
          disabled={loading}
        />
        <button type="submit" disabled={loading || !input.trim()}>
          <Send size={20} />
        </button>
      </form>
    </div>
  )
}

export default ChatInterface
