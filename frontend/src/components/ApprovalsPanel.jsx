import { useState, useEffect } from 'react'
import '../styles/ApprovalsPanel.css'

function ApprovalsPanel({ runId, onApprovalChange }) {
  const [approvals, setApprovals] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  // Poll for pending approvals
  useEffect(() => {
    if (!runId) return

    const fetchApprovals = async () => {
      try {
        const response = await fetch(`http://localhost:8000/api/approvals/?run_id=${runId}&status=pending`)
        if (!response.ok) throw new Error('Failed to fetch approvals')
        
        const data = await response.json()
        setApprovals(data.approvals || [])
        setError(null)
      } catch (err) {
        console.error('Error fetching approvals:', err)
        setError(err.message)
      }
    }

    // Fetch immediately
    fetchApprovals()

    // Poll every 2 seconds
    const interval = setInterval(fetchApprovals, 2000)

    return () => clearInterval(interval)
  }, [runId])

  const handleApprove = async (approvalId) => {
    setLoading(true)
    try {
      const response = await fetch(`http://localhost:8000/api/approvals/${approvalId}/respond`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          approved: true,
          approved_by: 'user'
        })
      })

      if (!response.ok) throw new Error('Failed to approve')

      // Remove from list
      setApprovals(prev => prev.filter(a => a.id !== approvalId))
      
      if (onApprovalChange) {
        onApprovalChange(approvalId, true)
      }
    } catch (err) {
      console.error('Error approving:', err)
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const handleReject = async (approvalId) => {
    setLoading(true)
    try {
      const response = await fetch(`http://localhost:8000/api/approvals/${approvalId}/respond`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          approved: false,
          approved_by: 'user'
        })
      })

      if (!response.ok) throw new Error('Failed to reject')

      // Remove from list
      setApprovals(prev => prev.filter(a => a.id !== approvalId))
      
      if (onApprovalChange) {
        onApprovalChange(approvalId, false)
      }
    } catch (err) {
      console.error('Error rejecting:', err)
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const getRiskLevelClass = (details) => {
    const riskLevel = details?.risk_level || 'medium'
    return `risk-${riskLevel}`
  }

  const getOperationIcon = (operation) => {
    if (operation.includes('push')) return '🚀'
    if (operation.includes('deploy')) return '📦'
    if (operation.includes('migration') || operation.includes('database')) return '🗄️'
    if (operation.includes('delete')) return '🗑️'
    return '⚠️'
  }

  if (!runId) {
    return null
  }

  if (approvals.length === 0) {
    return (
      <div className="approvals-panel empty">
        <div className="approvals-header">
          <h3>✅ Approvals</h3>
          <span className="approval-count">0 pending</span>
        </div>
        <div className="empty-state">
          <p>No pending approvals</p>
        </div>
      </div>
    )
  }

  return (
    <div className="approvals-panel">
      <div className="approvals-header">
        <h3>⚠️ Pending Approvals</h3>
        <span className="approval-count">{approvals.length}</span>
      </div>

      {error && (
        <div className="approval-error">
          <span>⚠️ {error}</span>
        </div>
      )}

      <div className="approvals-list">
        {approvals.map((approval) => (
          <div key={approval.id} className={`approval-item ${getRiskLevelClass(approval.details)}`}>
            <div className="approval-icon">
              {getOperationIcon(approval.operation)}
            </div>
            
            <div className="approval-content">
              <div className="approval-operation">
                {approval.operation.replace(/_/g, ' ')}
              </div>
              
              <div className="approval-description">
                {approval.description}
              </div>
              
              {approval.details && Object.keys(approval.details).length > 0 && (
                <div className="approval-details">
                  {approval.details.branch && (
                    <span className="detail-item">
                      <strong>Branch:</strong> {approval.details.branch}
                    </span>
                  )}
                  {approval.details.target && (
                    <span className="detail-item">
                      <strong>Target:</strong> {approval.details.target}
                    </span>
                  )}
                  {approval.details.files && approval.details.files.length > 0 && (
                    <span className="detail-item">
                      <strong>Files:</strong> {approval.details.files.length}
                    </span>
                  )}
                  {approval.details.commands && approval.details.commands.length > 0 && (
                    <div className="detail-commands">
                      <strong>Commands:</strong>
                      {approval.details.commands.map((cmd, idx) => (
                        <code key={idx}>{cmd}</code>
                      ))}
                    </div>
                  )}
                </div>
              )}
              
              <div className="approval-timestamp">
                {new Date(approval.created_at).toLocaleTimeString()}
              </div>
            </div>
            
            <div className="approval-actions">
              <button
                className="btn-approve"
                onClick={() => handleApprove(approval.id)}
                disabled={loading}
              >
                ✓ Approve
              </button>
              <button
                className="btn-reject"
                onClick={() => handleReject(approval.id)}
                disabled={loading}
              >
                ✗ Reject
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

export default ApprovalsPanel
