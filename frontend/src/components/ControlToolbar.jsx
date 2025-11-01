

import { Play, Square, Check, X, Settings } from 'lucide-react'
import '../styles/ControlToolbar.css'

function ControlToolbar({ runStatus, onStartRun, onStopRun, onApprove }) {
  const isRunning = runStatus === 'running'
  const isWaitingApproval = runStatus === 'waiting_approval'

  return (
    <div className="control-toolbar">
      <div className="toolbar-section">
        <button
          className="toolbar-btn start-btn"
          onClick={() => onStartRun && onStartRun('Execute the current plan')}
          disabled={isRunning}
          title="Start Run"
        >
          <Play size={16} />
          Start
        </button>
        
        <button
          className="toolbar-btn stop-btn"
          onClick={onStopRun}
          disabled={!isRunning}
          title="Stop Run"
        >
          <Square size={16} />
          Stop
        </button>
      </div>

      <div className="toolbar-section">
        <div className="status-indicator">
          <div className={`status-dot status-${runStatus}`}></div>
          <span className="status-text">
            {runStatus.charAt(0).toUpperCase() + runStatus.slice(1).replace('_', ' ')}
          </span>
        </div>
      </div>

      {isWaitingApproval && (
        <div className="toolbar-section approval-section">
          <button
            className="toolbar-btn approve-btn"
            onClick={() => onApprove(true)}
            title="Approve"
          >
            <Check size={16} />
            Approve
          </button>
          
          <button
            className="toolbar-btn reject-btn"
            onClick={() => onApprove(false)}
            title="Reject"
          >
            <X size={16} />
            Reject
          </button>
        </div>
      )}

      <div className="toolbar-section">
        <button
          className="toolbar-btn settings-btn"
          title="Settings"
        >
          <Settings size={16} />
        </button>
      </div>
    </div>
  )
}

export default ControlToolbar

