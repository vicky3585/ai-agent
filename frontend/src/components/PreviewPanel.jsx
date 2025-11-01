
import React, { useState, useEffect, useRef } from 'react';
import { ExternalLink, Play, Square, RotateCw, Activity, Terminal, AlertCircle } from 'lucide-react';
import '../styles/PreviewPanel.css';

const PreviewPanel = ({ runId }) => {
  const [previewStatus, setPreviewStatus] = useState(null);
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [autoRefresh, setAutoRefresh] = useState(true);
  const logsEndRef = useRef(null);
  const wsRef = useRef(null);

  const scrollToBottom = () => {
    logsEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [logs]);

  // Fetch preview status
  const fetchStatus = async () => {
    if (!runId) return;

    try {
      const response = await fetch(`http://localhost:8000/api/preview/status/${runId}`);
      const data = await response.json();
      setPreviewStatus(data);
      setError(null);
    } catch (err) {
      console.error('Error fetching preview status:', err);
      setError('Failed to fetch preview status');
    }
  };

  // Fetch logs
  const fetchLogs = async () => {
    if (!runId) return;

    try {
      const response = await fetch(`http://localhost:8000/api/preview/logs/${runId}?tail=100`);
      const data = await response.json();
      
      if (data.success) {
        setLogs(data.logs || []);
      }
    } catch (err) {
      console.error('Error fetching logs:', err);
    }
  };

  // Setup WebSocket for live logs
  const setupWebSocket = () => {
    if (!runId || !previewStatus?.exists || !previewStatus?.instance) return;

    // Close existing connection
    if (wsRef.current) {
      wsRef.current.close();
    }

    const ws = new WebSocket(`ws://localhost:8000/api/preview/logs/stream/${runId}`);
    
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.log) {
        setLogs(prev => [...prev, data.log].slice(-1000)); // Keep last 1000 lines
      }
    };

    ws.onerror = (err) => {
      console.error('WebSocket error:', err);
    };

    ws.onclose = () => {
      console.log('WebSocket closed');
    };

    wsRef.current = ws;

    // Send ping every 30 seconds to keep connection alive
    const pingInterval = setInterval(() => {
      if (ws.readyState === WebSocket.OPEN) {
        ws.send('ping');
      }
    }, 30000);

    return () => {
      clearInterval(pingInterval);
      ws.close();
    };
  };

  useEffect(() => {
    if (runId) {
      fetchStatus();
      fetchLogs();
    }
  }, [runId]);

  useEffect(() => {
    if (previewStatus?.exists && previewStatus?.instance?.status === 'running') {
      const cleanup = setupWebSocket();
      return cleanup;
    }
  }, [previewStatus]);

  // Auto-refresh status
  useEffect(() => {
    if (!autoRefresh || !runId) return;

    const interval = setInterval(() => {
      fetchStatus();
    }, 5000); // Refresh every 5 seconds

    return () => clearInterval(interval);
  }, [autoRefresh, runId]);

  // Start preview
  const handleStart = async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await fetch('http://localhost:8000/api/preview/start', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ run_id: runId })
      });

      const data = await response.json();
      
      if (data.success) {
        await fetchStatus();
        await fetchLogs();
      } else {
        setError(data.error || 'Failed to start preview');
      }
    } catch (err) {
      setError('Error starting preview: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  // Stop preview
  const handleStop = async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await fetch('http://localhost:8000/api/preview/stop', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ run_id: runId })
      });

      const data = await response.json();
      
      if (data.success) {
        await fetchStatus();
        if (wsRef.current) {
          wsRef.current.close();
        }
      } else {
        setError(data.error || 'Failed to stop preview');
      }
    } catch (err) {
      setError('Error stopping preview: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  // Restart preview
  const handleRestart = async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await fetch('http://localhost:8000/api/preview/restart', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ run_id: runId })
      });

      const data = await response.json();
      
      if (data.success) {
        await fetchStatus();
        await fetchLogs();
      } else {
        setError(data.error || 'Failed to restart preview');
      }
    } catch (err) {
      setError('Error restarting preview: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'running': return 'status-running';
      case 'starting': return 'status-starting';
      case 'building': return 'status-building';
      case 'stopped': return 'status-stopped';
      case 'error': return 'status-error';
      default: return '';
    }
  };

  const getHealthColor = (healthy) => {
    return healthy ? 'health-healthy' : 'health-unhealthy';
  };

  if (!runId) {
    return (
      <div className="preview-panel">
        <div className="preview-empty">
          <Terminal size={48} />
          <p>No active run. Start a run to see preview.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="preview-panel">
      <div className="preview-header">
        <h3><Activity size={20} /> Preview</h3>
        <div className="preview-controls">
          {previewStatus?.exists && previewStatus?.instance?.status === 'running' ? (
            <>
              <button 
                onClick={handleRestart} 
                disabled={loading}
                className="btn-icon"
                title="Restart"
              >
                <RotateCw size={16} />
              </button>
              <button 
                onClick={handleStop} 
                disabled={loading}
                className="btn-danger"
                title="Stop"
              >
                <Square size={16} /> Stop
              </button>
            </>
          ) : (
            <button 
              onClick={handleStart} 
              disabled={loading}
              className="btn-primary"
              title="Start Preview"
            >
              <Play size={16} /> Start
            </button>
          )}
        </div>
      </div>

      {error && (
        <div className="preview-error">
          <AlertCircle size={16} />
          <span>{error}</span>
        </div>
      )}

      {previewStatus?.exists && previewStatus?.instance && (
        <>
          <div className="preview-info">
            <div className="info-row">
              <span className="info-label">Status:</span>
              <span className={`status-badge ${getStatusColor(previewStatus.instance.status)}`}>
                {previewStatus.instance.status}
              </span>
            </div>

            {previewStatus.instance.preview_url && (
              <div className="info-row">
                <span className="info-label">URL:</span>
                <a 
                  href={previewStatus.instance.preview_url} 
                  target="_blank" 
                  rel="noopener noreferrer"
                  className="preview-url"
                >
                  {previewStatus.instance.preview_url}
                  <ExternalLink size={14} />
                </a>
              </div>
            )}

            {previewStatus.instance.port && (
              <div className="info-row">
                <span className="info-label">Port:</span>
                <span>{previewStatus.instance.port}</span>
              </div>
            )}

            {previewStatus.health && (
              <div className="info-row">
                <span className="info-label">Health:</span>
                <span className={`health-badge ${getHealthColor(previewStatus.health.healthy)}`}>
                  {previewStatus.health.healthy ? '✓ Healthy' : '✗ Unhealthy'}
                </span>
              </div>
            )}

            {previewStatus.instance.metadata?.app_type && (
              <div className="info-row">
                <span className="info-label">Type:</span>
                <span className="app-type">{previewStatus.instance.metadata.app_type}</span>
              </div>
            )}
          </div>

          <div className="preview-logs">
            <div className="logs-header">
              <span><Terminal size={14} /> Logs</span>
              <label className="auto-refresh">
                <input 
                  type="checkbox" 
                  checked={autoRefresh}
                  onChange={(e) => setAutoRefresh(e.target.checked)}
                />
                Auto-refresh
              </label>
            </div>
            <div className="logs-content">
              {logs.length > 0 ? (
                logs.map((log, index) => (
                  <div key={index} className="log-line">
                    {log}
                  </div>
                ))
              ) : (
                <div className="logs-empty">No logs yet...</div>
              )}
              <div ref={logsEndRef} />
            </div>
          </div>
        </>
      )}

      {!previewStatus?.exists && !loading && (
        <div className="preview-not-started">
          <Terminal size={32} />
          <p>Preview not started</p>
          <p className="preview-hint">Click "Start" to launch a preview of your application</p>
        </div>
      )}

      {loading && (
        <div className="preview-loading">
          <div className="spinner"></div>
          <p>Loading...</p>
        </div>
      )}
    </div>
  );
};

export default PreviewPanel;
