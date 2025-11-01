
import { useState } from 'react'
import Sidebar from './components/Sidebar'
import IDELayout from './components/IDELayout'
import ChatInterface from './components/ChatInterface'
import './styles/App.css'

function App() {
  const [currentView, setCurrentView] = useState('ide') // 'ide' or 'chat'

  return (
    <div className="app">
      <Sidebar
        currentView={currentView}
        onViewChange={setCurrentView}
      />
      
      {currentView === 'ide' ? (
        <IDELayout />
      ) : (
        <ChatInterface />
      )}
    </div>
  )
}

export default App
