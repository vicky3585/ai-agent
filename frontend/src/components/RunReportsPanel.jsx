/**
 * Phase 5: Run Reports Panel Component
 * Displays list of run reports with detailed views
 */

import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './RunReportsPanel.css';

const RunReportsPanel = ({ runId }) => {
  const [reports, setReports] = useState([]);
  const [selectedReport, setSelectedReport] = useState(null);
  const [detailedReport, setDetailedReport] = useState(null);
  const [loading, setLoading] = useState(false);
  const [filter, setFilter] = useState('all'); // all, completed, failed
  const [viewMode, setViewMode] = useState('list'); // list, detail

  useEffect(() => {
    fetchReports();
  }, [filter]);

  useEffect(() => {
    if (runId) {
      fetchReportByRunId(runId);
    }
  }, [runId]);

  const fetchReports = async () => {
    setLoading(true);
    try {
      const statusParam = filter !== 'all' ? `&status=${filter}` : '';
      const response = await axios.get(`/api/phase5/reports/list/all?limit=50${statusParam}`);
      if (response.data.success) {
        setReports(response.data.reports);
      }
    } catch (err) {
      console.error('Failed to fetch reports:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchReportByRunId = async (id) => {
    try {
      const response = await axios.get(`/api/phase5/reports/${id}`);
      if (response.data.success) {
        setDetailedReport(response.data.report);
        setSelectedReport(id);
      }
    } catch (err) {
      console.error('Failed to fetch report:', err);
    }
  };

  const downloadReport = async (id, format) => {
    try {
      const response = await axios.get(
        `/api/phase5/reports/${id}/${format}`,
        { responseType: 'blob' }
      );

      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `report-${id}.${format}`);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (err) {
      console.error('Failed to download report:', err);
      alert('Failed to download report');
    }
  };

  const getStatusBadge = (status) => {
    const badges = {
      'completed': { label: '✅ Completed', class: 'status-completed' },
      'failed': { label: '❌ Failed', class: 'status-failed' },
      'cancelled': { label: '⚠️ Cancelled', class: 'status-cancelled' },
      'running': { label: '🔄 Running', class: 'status-running' }
    };

    const badge = badges[status] || { label: status, class: 'status-unknown' };
    return <span className={`status-badge ${badge.class}`}>{badge.label}</span>;
  };

  const getDeployStatusBadge = (status) => {
    const badges = {
      'pending': { label: '⏳ Pending', class: 'deploy-pending' },
      'approval_requested': { label: '🔔 Approval Requested', class: 'deploy-approval' },
      'approved': { label: '✅ Approved', class: 'deploy-approved' },
      'deploying': { label: '🚀 Deploying', class: 'deploy-deploying' },
      'deployed': { label: '✅ Deployed', class: 'deploy-deployed' },
      'failed': { label: '❌ Failed', class: 'deploy-failed' },
      'rolled_back': { label: '⏮️ Rolled Back', class: 'deploy-rolled-back' }
    };

    const badge = badges[status] || { label: status, class: 'deploy-unknown' };
    return <span className={`deploy-badge ${badge.class}`}>{badge.label}</span>;
  };

  const formatDuration = (seconds) => {
    if (!seconds) return 'N/A';
    if (seconds < 60) return `${seconds.toFixed(0)}s`;
    const minutes = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${minutes}m ${secs.toFixed(0)}s`;
  };

  const renderReportList = () => (
    <div className="reports-list">
      <div className="reports-header">
        <h3>📊 Run Reports</h3>
        <div className="reports-filters">
          <button
            className={filter === 'all' ? 'filter-active' : ''}
            onClick={() => setFilter('all')}
          >
            All
          </button>
          <button
            className={filter === 'completed' ? 'filter-active' : ''}
            onClick={() => setFilter('completed')}
          >
            Completed
          </button>
          <button
            className={filter === 'failed' ? 'filter-active' : ''}
            onClick={() => setFilter('failed')}
          >
            Failed
          </button>
        </div>
      </div>

      {loading ? (
        <div className="loading-state">
          <div className="spinner"></div>
          <p>Loading reports...</p>
        </div>
      ) : reports.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon">📋</div>
          <p>No reports found</p>
        </div>
      ) : (
        <div className="reports-items">
          {reports.map((report) => (
            <div
              key={report.run_id}
              className={`report-item ${selectedReport === report.run_id ? 'selected' : ''}`}
              onClick={() => {
                setSelectedReport(report.run_id);
                fetchReportByRunId(report.run_id);
                setViewMode('detail');
              }}
            >
              <div className="report-item-header">
                {getStatusBadge(report.status)}
                <span className="report-time">
                  {new Date(report.timestamp).toLocaleString()}
                </span>
              </div>
              <div className="report-item-content">
                <p className="report-prompt">{report.prompt}</p>
                <div className="report-item-stats">
                  <span>📝 {report.files_changed?.length || 0} files</span>
                  <span>🔄 {report.retry_attempts || 0} retries</span>
                  <span>⏱️ {formatDuration(report.duration_seconds)}</span>
                </div>
                <div className="report-item-deploy">
                  {getDeployStatusBadge(report.deploy_status || 'pending')}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );

  const renderReportDetail = () => {
    if (!detailedReport) {
      return (
        <div className="loading-state">
          <div className="spinner"></div>
          <p>Loading report details...</p>
        </div>
      );
    }

    return (
      <div className="report-detail">
        <div className="report-detail-header">
          <button className="btn-back" onClick={() => setViewMode('list')}>
            ← Back to List
          </button>
          <div className="report-actions">
            <button
              className="btn-download"
              onClick={() => downloadReport(detailedReport.run_id, 'json')}
            >
              📥 JSON
            </button>
            <button
              className="btn-download"
              onClick={() => downloadReport(detailedReport.run_id, 'markdown')}
            >
              📥 Markdown
            </button>
          </div>
        </div>

        <div className="report-detail-content">
          {/* Summary Section */}
          <div className="detail-section">
            <h4>📋 Summary</h4>
            <div className="detail-grid">
              <div className="detail-item">
                <span className="detail-label">Run ID:</span>
                <span className="detail-value run-id">{detailedReport.run_id}</span>
              </div>
              <div className="detail-item">
                <span className="detail-label">Status:</span>
                {getStatusBadge(detailedReport.status)}
              </div>
              <div className="detail-item">
                <span className="detail-label">Duration:</span>
                <span className="detail-value">
                  {formatDuration(detailedReport.duration_seconds)}
                </span>
              </div>
              <div className="detail-item">
                <span className="detail-label">Deploy Status:</span>
                {getDeployStatusBadge(detailedReport.deploy_status)}
              </div>
            </div>
            <div className="detail-prompt">
              <strong>Prompt:</strong>
              <p>{detailedReport.prompt}</p>
            </div>
            {detailedReport.outcome_summary && (
              <div className="detail-outcome">
                <strong>Outcome:</strong>
                <p>{detailedReport.outcome_summary}</p>
              </div>
            )}
          </div>

          {/* Decisions Section */}
          {detailedReport.decisions?.length > 0 && (
            <div className="detail-section">
              <h4>🧠 Decisions ({detailedReport.decisions.length})</h4>
              <div className="decisions-list">
                {detailedReport.decisions.map((decision, index) => (
                  <div key={index} className="decision-item">
                    <div className="decision-header">
                      <span className="decision-type">{decision.decision_type}</span>
                      <span className="decision-time">
                        {new Date(decision.timestamp).toLocaleTimeString()}
                      </span>
                    </div>
                    <p className="decision-reasoning">
                      <strong>Reasoning:</strong> {decision.reasoning}
                    </p>
                    <p className="decision-action">
                      <strong>Action:</strong> {decision.action_taken}
                    </p>
                    {decision.outcome && (
                      <p className="decision-outcome">
                        <strong>Outcome:</strong> {decision.outcome}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Files Changed Section */}
          {detailedReport.files_changed?.length > 0 && (
            <div className="detail-section">
              <h4>📝 Files Changed ({detailedReport.files_changed.length})</h4>
              <div className="files-list">
                {detailedReport.files_changed.map((file, index) => (
                  <div key={index} className="file-item">
                    <div className="file-header">
                      <span className={`file-operation op-${file.operation}`}>
                        {file.operation === 'created' && '✨'}
                        {file.operation === 'modified' && '✏️'}
                        {file.operation === 'deleted' && '🗑️'}
                        {file.operation}
                      </span>
                      <span className="file-path">{file.path}</span>
                    </div>
                    <div className="file-stats">
                      <span className="lines-added">+{file.lines_added}</span>
                      <span className="lines-removed">-{file.lines_removed}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Test Results Section */}
          {detailedReport.test_results?.total_tests > 0 && (
            <div className="detail-section">
              <h4>🧪 Test Results</h4>
              <div className="test-summary">
                <div className="test-stat">
                  <span className="test-label">Total:</span>
                  <span className="test-value">{detailedReport.test_results.total_tests}</span>
                </div>
                <div className="test-stat">
                  <span className="test-label">Passed:</span>
                  <span className="test-value passed">
                    {detailedReport.test_results.passed_tests}
                  </span>
                </div>
                <div className="test-stat">
                  <span className="test-label">Failed:</span>
                  <span className="test-value failed">
                    {detailedReport.test_results.failed_tests}
                  </span>
                </div>
                <div className="test-stat">
                  <span className="test-label">Duration:</span>
                  <span className="test-value">
                    {detailedReport.test_results.duration_seconds?.toFixed(2)}s
                  </span>
                </div>
              </div>
            </div>
          )}

          {/* Preview URL Section */}
          {detailedReport.preview_url && (
            <div className="detail-section">
              <h4>🔍 Preview</h4>
              <a
                href={detailedReport.preview_url}
                target="_blank"
                rel="noopener noreferrer"
                className="preview-link"
              >
                {detailedReport.preview_url} 🔗
              </a>
            </div>
          )}

          {/* Rollback Section */}
          {detailedReport.rollback_available && (
            <div className="detail-section">
              <h4>⏮️ Rollback</h4>
              <div className="rollback-info">
                <p>✅ Rollback script is available</p>
                {detailedReport.rollback_script_path && (
                  <code className="script-path">
                    {detailedReport.rollback_script_path}
                  </code>
                )}
              </div>
            </div>
          )}

          {/* Errors Section */}
          {detailedReport.error_messages?.length > 0 && (
            <div className="detail-section">
              <h4>❌ Errors ({detailedReport.error_messages.length})</h4>
              <div className="errors-list">
                {detailedReport.error_messages.map((error, index) => (
                  <div key={index} className="error-item">
                    {error}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    );
  };

  return (
    <div className="run-reports-panel">
      {viewMode === 'list' ? renderReportList() : renderReportDetail()}
    </div>
  );
};

export default RunReportsPanel;
