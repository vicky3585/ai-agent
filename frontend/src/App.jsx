
import { useState, useEffect } from 'react'
import Sidebar from './components/Sidebar'
import ChatInterface from './components/ChatInterface'
import { conversationsAPI } from './services/api'
import './styles/App.css'

function App() {
  const [conversations, setConversations] = useState([])
  const [currentConversation, setCurrentConversation] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadConversations()
  }, [])

  const loadConversations = async () => {
    try {
      const data = await conversationsAPI.getAll()
      setConversations(data)
      
      // If no conversations, create one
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

  if (loading) {
    return <div className="loading">Loading...</div>
  }

  return (
    <div className="app">
      <Sidebar
        conversations={conversations}
        currentConversation={currentConversation}
        onSelectConversation={setCurrentConversation}
        onNewConversation={createNewConversation}
        onDeleteConversation={deleteConversation}
      />
      <ChatInterface
        conversation={currentConversation}
        onUpdateTitle={updateConversationTitle}
      />
    </div>
  )
}

export default App
