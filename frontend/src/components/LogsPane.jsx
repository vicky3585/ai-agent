

import { useState, useEffect, useRef } from 'react'
import { Terminal, Trash2, AlertCircle, CheckCircle, Info, Wrench } from 'lucide-react'
import '../styles/LogsPane.css'

function LogsPane({ logs, runStatus, onClearLogs }) {
  const logsEndRef = useRef(null)
  const [autoScroll, setAutoScroll] = useState(true)

  useEffect(() => {
    if (autoScroll) {
      scrollToBottom()
    }
  }, [logs, autoScroll])

  const scrollToBottom = () => {
    logsEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  const getLogIcon = (level) => {
    switch (level) {
      case 'success':
        return <CheckCircle size={16} className="log-icon success" />
      case 'error':
        return <AlertCircle size={16} className="log-icon error" />
      case 'warning':
        return <AlertCircle size={16} className="log-icon warning" />
      case 'tool':
        return <Wrench size={16} className="log-icon tool" />
      default:
        return <Info size={16} className="log-icon info" />
    }
  }

  const formatTimestamp = (timestamp) => {
    return new Date(timestamp).toLocaleTimeString([], {
      hour12: false,
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit'
    })
  }

  const getStatusColor = (status) => {
    switch (status) {
      case 'running':
        return 'status-running'
      case 'completed':
        return 'status-completed'
      case 'error':
        return 'status-error'
      case 'cancelled':
        return 'status-cancelled'
      default:
        return 'status-idle'
    }
  }

  return (
    <div className="logs-pane">
      <div className="pane-header">
        <div className="header-title">
          <Terminal size={16} />
          <span>Execution Logs</span>
        </div>
        
        <div className="header-controls">
          <div className={`run-status ${getStatusColor(runStatus)}`}>
            <div className="status-dot"></div>
            {runStatus.charAt(0).toUpperCase() + runStatus.slice(1)}
          </div>
          
          <button
            className="clear-logs-btn"
            onClick={onClearLogs}
            title="Clear logs"
            disabled={logs.length === 0}
          >
            <Trash2 size={14} />
          </button>
        </div>
      </div>

      <div className="logs-content">
        {logs.length === 0 ? (
          <div className="empty-logs">
            <Terminal size={32} />
            <p>No logs yet</p>
            <small>Execution logs will appear here when you start a run</small>
          </div>
        ) : (
          <div className="logs-list">
            {logs.map((log, index) => (
              <div key={`${log.id}-${index}`} className={`log-entry log-${log.level}`}>
                <div className="log-header">
                  {getLogIcon(log.level)}
                  <span className="log-timestamp">
                    {formatTimestamp(log.timestamp)}
                  </span>
                </div>
                <div className="log-message">
                  {log.message}
                </div>
                {log.metadata && (
                  <div className="log-metadata">
                    {JSON.stringify(log.metadata, null, 2)}
                  </div>
                )}
              </div>
            ))}
            <div ref={logsEndRef} />
          </div>
        )}
      </div>

      <div className="logs-footer">
        <div className="footer-info">
          {logs.length > 0 && (
            <span className="log-count">{logs.length} log entries</span>
          )}
        </div>
        
        <label className="auto-scroll-toggle">
          <input
            type="checkbox"
            checked={autoScroll}
            onChange={(e) => setAutoScroll(e.target.checked)}
          />
          Auto-scroll
        </label>
      </div>
    </div>
  )
}

export default LogsPane

