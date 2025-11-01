

import { useState } from 'react'
import { Send, FileText } from 'lucide-react'
import '../styles/PromptPane.css'

function PromptPane({ onStartRun, runStatus, currentRun }) {
  const [prompt, setPrompt] = useState('')
  const [planDescription, setPlanDescription] = useState('')

  const handleSubmit = (e) => {
    e.preventDefault()
    if (!prompt.trim() || runStatus === 'running') return
    
    onStartRun(prompt.trim())
    setPlanDescription(prompt.trim())
  }

  const isRunning = runStatus === 'running'

  return (
    <div className="prompt-pane">
      <div className="pane-header">
        <div className="header-title">
          <FileText size={16} />
          <span>Prompt & Plan</span>
        </div>
      </div>

      <div className="pane-content">
        <form onSubmit={handleSubmit} className="prompt-form">
          <div className="form-group">
            <label htmlFor="prompt">Instructions</label>
            <textarea
              id="prompt"
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="Enter your instructions for the AI agent here..."
              rows={6}
              disabled={isRunning}
            />
          </div>

          <button
            type="submit"
            className="start-button"
            disabled={!prompt.trim() || isRunning}
          >
            <Send size={16} />
            {isRunning ? 'Running...' : 'Start Run'}
          </button>
        </form>

        {planDescription && (
          <div className="current-plan">
            <h3>Current Plan</h3>
            <div className="plan-content">
              <p>{planDescription}</p>
              {currentRun && (
                <div className="plan-metadata">
                  <small>
                    Started: {new Date(currentRun.created_at).toLocaleTimeString()}
                  </small>
                  <br />
                  <small>Status: {runStatus}</small>
                </div>
              )}
            </div>
          </div>
        )}

        <div className="usage-tips">
          <h4>Usage Tips</h4>
          <ul>
            <li>Be specific about what you want to accomplish</li>
            <li>Mention any files or directories to focus on</li>
            <li>Include context about the codebase if relevant</li>
            <li>Ask for explanations or documentation updates</li>
          </ul>
        </div>
      </div>
    </div>
  )
}

export default PromptPane

