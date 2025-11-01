

import { useState, useEffect, useRef } from 'react'
import { Send, Bot, User, Loader, Wrench } from 'lucide-react'
import { chatAPI, conversationsAPI } from '../services/api'
import '../styles/ChatInterface.css'

function ChatInterface() {
  const [conversations, setConversations] = useState([])
  const [currentConversation, setCurrentConversation] = useState(null)
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [initialLoading, setInitialLoading] = useState(true)
  const messagesEndRef = useRef(null)

  useEffect(() => {
    loadConversations()
  }, [])

  useEffect(() => {
    if (currentConversation) {
      loadMessages()
    }
  }, [currentConversation])

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const loadConversations = async () => {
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
      setInitialLoading(false)
    }
  }

  const createNewConversation = async () => {
    try {
      const newConv = await conversationsAPI.create({ title: 'New Conversation' })
      setConversations([newConv, ...conversations])
      setCurrentConversation(newConv)
      setMessages([])
    } catch (error) {
      console.error('Failed to create conversation:', error)
    }
  }

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  const loadMessages = async () => {
    try {
      const data = await conversationsAPI.getById(currentConversation.id)
      setMessages(data.messages || [])
    } catch (error) {
      console.error('Failed to load messages:', error)
    }
  }

  const updateConversationTitle = async (id, title) => {
    try {
      await conversationsAPI.update(id, { title })
      setConversations(conversations.map(c => 
        c.id === id ? { ...c, title } : c
      ))
    } catch (error) {
      console.error('Failed to update conversation:', error)
    }
  }

  const handleSendMessage = async (e) => {
    e.preventDefault()
    if (!input.trim() || loading || !currentConversation) return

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
      const response = await chatAPI.sendMessage(currentConversation.id, userMessage)
      
      // If it's the first message, update conversation title
      if (messages.length === 0) {
        const title = userMessage.substring(0, 50) + (userMessage.length > 50 ? '...' : '')
        updateConversationTitle(currentConversation.id, title)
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

  if (initialLoading) {
    return (
      <div className="chat-interface">
        <div className="loading-container">
          <Loader size={32} className="spinner" />
          <p>Loading conversations...</p>
        </div>
      </div>
    )
  }

  if (!currentConversation) {
    return (
      <div className="chat-interface">
        <div className="empty-state">
          <Bot size={64} />
          <h2>Welcome to FVS-Agent</h2>
          <p>Start a new conversation to begin</p>
          <button 
            className="create-conversation-btn"
            onClick={createNewConversation}
          >
            Create New Conversation
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="chat-interface">
      <div className="chat-header">
        <h2>{currentConversation.title}</h2>
        <div className="conversation-actions">
          <button 
            className="new-conversation-btn"
            onClick={createNewConversation}
            title="New Conversation"
          >
            New Chat
          </button>
        </div>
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

