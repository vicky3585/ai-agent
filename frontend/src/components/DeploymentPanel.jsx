/**
 * Phase 5: Deployment Panel Component
 * Displays deployment controls, status, and rollback options
 */

import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './DeploymentPanel.css';

const DeploymentPanel = ({ runId, workspacePath }) => {
  const [deployments, setDeployments] = useState([]);
  const [currentDeployment, setCurrentDeployment] = useState(null);
  const [pendingApprovals, setPendingApprovals] = useState([]);
  const [healthStatus, setHealthStatus] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Fetch deployments for current run
  useEffect(() => {
    if (runId) {
      fetchDeployments();
      fetchPendingApprovals();
    }
  }, [runId]);

  // Auto-refresh health status
  useEffect(() => {
    if (currentDeployment?.deployment_id) {
      const interval = setInterval(() => {
        fetchHealthStatus(currentDeployment.deployment_id);
      }, 10000); // Every 10 seconds

      return () => clearInterval(interval);
    }
  }, [currentDeployment]);

  const fetchDeployments = async () => {
    try {
      const response = await axios.get(`/api/phase5/deployment/list?run_id=${runId}`);
      if (response.data.success) {
        setDeployments(response.data.deployments);
        if (response.data.deployments.length > 0) {
          setCurrentDeployment(response.data.deployments[0]);
        }
      }
    } catch (err) {
      console.error('Failed to fetch deployments:', err);
    }
  };

  const fetchPendingApprovals = async () => {
    try {
      const response = await axios.get(`/api/phase5/deployment/approvals/pending?run_id=${runId}`);
      if (response.data.success) {
        setPendingApprovals(response.data.approvals);
      }
    } catch (err) {
      console.error('Failed to fetch approvals:', err);
    }
  };

  const fetchHealthStatus = async (deploymentId) => {
    try {
      const response = await axios.get(`/api/phase5/deployment/health/${deploymentId}`);
      if (response.data.success) {
        setHealthStatus(response.data);
      }
    } catch (err) {
      console.error('Failed to fetch health status:', err);
    }
  };

  const requestDeployment = async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await axios.post('/api/phase5/deployment/request', {
        run_id: runId,
        workspace_path: workspacePath,
        environment: 'staging',
        metadata: {
          timestamp: new Date().toISOString()
        }
      });

      if (response.data.success) {
        alert('Deployment requested! Waiting for approval...');
        fetchDeployments();
        fetchPendingApprovals();
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to request deployment');
    } finally {
      setLoading(false);
    }
  };

  const approveDeployment = async (approvalId) => {
    setLoading(true);
    setError(null);

    try {
      const response = await axios.post('/api/phase5/deployment/approve', {
        approval_id: approvalId,
        approved: true,
        responded_by: 'user',
        notes: 'Approved from UI'
      });

      if (response.data.success) {
        alert('Deployment approved and initiated!');
        fetchDeployments();
        fetchPendingApprovals();
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to approve deployment');
    } finally {
      setLoading(false);
    }
  };

  const executeRollback = async (deploymentId, scriptId) => {
    if (!confirm('Are you sure you want to rollback this deployment?')) {
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const response = await axios.post('/api/phase5/deployment/rollback', {
        deployment_id: deploymentId,
        script_id: scriptId,
        reason: 'Manual rollback from UI'
      });

      if (response.data.success) {
        alert('Rollback executed successfully!');
        fetchDeployments();
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to execute rollback');
    } finally {
      setLoading(false);
    }
  };

  const getStatusBadge = (status) => {
    const badges = {
      'pending_approval': { label: '⏳ Pending Approval', class: 'status-pending' },
      'approved': { label: '✅ Approved', class: 'status-approved' },
      'deploying': { label: '🚀 Deploying', class: 'status-deploying' },
      'deployed': { label: '✅ Deployed', class: 'status-deployed' },
      'failed': { label: '❌ Failed', class: 'status-failed' },
      'rolled_back': { label: '⏮️ Rolled Back', class: 'status-rolled-back' }
    };

    const badge = badges[status] || { label: status, class: 'status-unknown' };
    return <span className={`status-badge ${badge.class}`}>{badge.label}</span>;
  };

  const getHealthBadge = (status) => {
    if (!status) return null;

    const badges = {
      'healthy': { label: '✅ Healthy', class: 'health-healthy' },
      'unhealthy': { label: '❌ Unhealthy', class: 'health-unhealthy' },
      'checking': { label: '🔄 Checking', class: 'health-checking' },
      'unknown': { label: '❓ Unknown', class: 'health-unknown' }
    };

    const badge = badges[status] || badges['unknown'];
    return <span className={`health-badge ${badge.class}`}>{badge.label}</span>;
  };

  const getRiskLevelBadge = (level) => {
    const badges = {
      'low': { label: '🟢 Low Risk', class: 'risk-low' },
      'medium': { label: '🟡 Medium Risk', class: 'risk-medium' },
      'high': { label: '🔴 High Risk', class: 'risk-high' }
    };

    const badge = badges[level] || badges['medium'];
    return <span className={`risk-badge ${badge.class}`}>{badge.label}</span>;
  };

  return (
    <div className="deployment-panel">
      <div className="deployment-header">
        <h3>🚀 Deployment</h3>
        <button
          className="btn-deploy"
          onClick={requestDeployment}
          disabled={loading || !runId}
        >
          {loading ? 'Processing...' : 'Deploy to Staging'}
        </button>
      </div>

      {error && (
        <div className="deployment-error">
          <span className="error-icon">⚠️</span>
          {error}
        </div>
      )}

      {/* Pending Approvals */}
      {pendingApprovals.length > 0 && (
        <div className="pending-approvals">
          <h4>⏳ Pending Approvals ({pendingApprovals.length})</h4>
          {pendingApprovals.map((approval) => (
            <div key={approval.approval_id} className="approval-card">
              <div className="approval-header">
                <span className="approval-type">{approval.request_type}</span>
                {getRiskLevelBadge(approval.risk_level)}
              </div>
              <div className="approval-details">
                <p><strong>Reason:</strong> {approval.reason}</p>
                <p><strong>Changes:</strong> {approval.changes_summary}</p>
                <p className="approval-time">
                  Requested: {new Date(approval.requested_at).toLocaleString()}
                </p>
              </div>
              <div className="approval-actions">
                <button
                  className="btn-approve"
                  onClick={() => approveDeployment(approval.approval_id)}
                  disabled={loading}
                >
                  ✅ Approve
                </button>
                <button className="btn-reject" disabled={loading}>
                  ❌ Reject
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Current Deployment */}
      {currentDeployment && (
        <div className="current-deployment">
          <h4>📊 Current Deployment</h4>
          <div className="deployment-card">
            <div className="deployment-info">
              <div className="info-row">
                <span className="info-label">Status:</span>
                {getStatusBadge(currentDeployment.status)}
              </div>
              <div className="info-row">
                <span className="info-label">Environment:</span>
                <span className="info-value">{currentDeployment.environment}</span>
              </div>
              <div className="info-row">
                <span className="info-label">Deployment ID:</span>
                <span className="info-value deployment-id">
                  {currentDeployment.deployment_id}
                </span>
              </div>
              {currentDeployment.deployment_url && (
                <div className="info-row">
                  <span className="info-label">URL:</span>
                  <a
                    href={currentDeployment.deployment_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="deployment-url"
                  >
                    {currentDeployment.deployment_url} 🔗
                  </a>
                </div>
              )}
            </div>

            {/* Health Status */}
            {healthStatus && (
              <div className="health-status">
                <h5>💓 Health Status</h5>
                <div className="health-info">
                  <div className="info-row">
                    <span className="info-label">Status:</span>
                    {getHealthBadge(healthStatus.latest_check?.status)}
                  </div>
                  <div className="info-row">
                    <span className="info-label">Health Score:</span>
                    <span className="health-score">
                      {healthStatus.health_percentage.toFixed(0)}%
                    </span>
                    <span className="health-count">
                      ({healthStatus.healthy_count}/{healthStatus.total_checks})
                    </span>
                  </div>
                  {healthStatus.latest_check?.response_time_ms && (
                    <div className="info-row">
                      <span className="info-label">Response Time:</span>
                      <span className="info-value">
                        {healthStatus.latest_check.response_time_ms}ms
                      </span>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Rollback */}
            {currentDeployment.rollback_available && currentDeployment.status !== 'rolled_back' && (
              <div className="rollback-section">
                <h5>⏮️ Rollback Available</h5>
                <p className="rollback-info">
                  A rollback script is available if you need to revert this deployment.
                </p>
                <button
                  className="btn-rollback"
                  onClick={() => executeRollback(
                    currentDeployment.deployment_id,
                    currentDeployment.rollback_script_id
                  )}
                  disabled={loading}
                >
                  ⏮️ Execute Rollback
                </button>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Deployment History */}
      {deployments.length > 1 && (
        <div className="deployment-history">
          <h4>📜 Deployment History</h4>
          <div className="history-list">
            {deployments.slice(1, 6).map((deployment) => (
              <div
                key={deployment.deployment_id}
                className="history-item"
                onClick={() => setCurrentDeployment(deployment)}
              >
                <div className="history-status">
                  {getStatusBadge(deployment.status)}
                </div>
                <div className="history-details">
                  <span className="history-id">{deployment.deployment_id}</span>
                  <span className="history-time">
                    {new Date(deployment.created_at).toLocaleString()}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Empty State */}
      {deployments.length === 0 && !loading && (
        <div className="empty-state">
          <div className="empty-icon">🚀</div>
          <p>No deployments yet</p>
          <p className="empty-hint">
            Click "Deploy to Staging" to deploy your application
          </p>
        </div>
      )}
    </div>
  );
};

export default DeploymentPanel;
