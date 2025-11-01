import { useState, useEffect } from 'react';
import { BarChart, Activity, Loader, TrendingUp, Clock, Zap } from 'lucide-react';
import {
  LineChart, Line, BarChart as RechartsBar, Bar,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer
} from 'recharts';
import { analyticsService } from '../services/analytics';
import './AnalyticsPanel.css';

function AnalyticsPanel() {
  const [stats, setStats] = useState(null);
  const [timeline, setTimeline] = useState([]);
  const [recentRuns, setRecentRuns] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [timeRange, setTimeRange] = useState(7); // days

  useEffect(() => {
    loadAnalytics();
    const interval = setInterval(loadAnalytics, 30000); // Refresh every 30s
    return () => clearInterval(interval);
  }, [timeRange]);

  const loadAnalytics = async () => {
    try {
      setLoading(true);
      setError(null);

      const [statsData, timelineData, runsData] = await Promise.all([
        analyticsService.getRecentStats(timeRange),
        analyticsService.getTimeline(timeRange),
        analyticsService.getRuns({ limit: 20 })
      ]);

      setStats(statsData);
      setTimeline(timelineData);
      setRecentRuns(runsData);
    } catch (err) {
      setError('Failed to load analytics');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const formatDuration = (seconds) => {
    if (!seconds) return 'N/A';
    if (seconds < 60) return `${seconds.toFixed(1)}s`;
    return `${(seconds / 60).toFixed(1)}m`;
  };

  const formatDate = (dateString) => {
    const date = new Date(dateString);
    return date.toLocaleDateString();
  };

  const formatDateTime = (dateString) => {
    const date = new Date(dateString);
    return date.toLocaleString();
  };

  if (loading && !stats) {
    return (
      <div className="analytics-panel">
        <div className="analytics-header">
          <h2><Activity size={20} /> Analytics</h2>
        </div>
        <div className="loading-container">
          <Loader className="spinner" size={32} />
          <p>Loading analytics...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="analytics-panel">
        <div className="analytics-header">
          <h2><Activity size={20} /> Analytics</h2>
        </div>
        <div className="error-container">
          <p>{error}</p>
          <button className="btn btn-primary" onClick={loadAnalytics}>
            Retry
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="analytics-panel">
      <div className="analytics-header">
        <h2><Activity size={20} /> Analytics</h2>
        <div className="analytics-controls">
          <select value={timeRange} onChange={(e) => setTimeRange(Number(e.target.value))}>
            <option value={7}>Last 7 days</option>
            <option value={14}>Last 14 days</option>
            <option value={30}>Last 30 days</option>
          </select>
        </div>
      </div>

      <div className="analytics-content">
        {/* Summary Cards */}
        <div className="stats-grid">
          <div className="stat-card runs">
            <div className="stat-label">Total Runs</div>
            <div className="stat-value">{stats?.total_runs || 0}</div>
            <div className="stat-subtitle">
              {stats?.successful_runs || 0} successful
            </div>
          </div>

          <div className="stat-card success">
            <div className="stat-label">Success Rate</div>
            <div className="stat-value">{stats?.success_rate?.toFixed(1) || 0}%</div>
            <div className="stat-subtitle">
              {stats?.total_runs - stats?.successful_runs || 0} failed
            </div>
          </div>

          <div className="stat-card time">
            <div className="stat-label">Avg Build Time</div>
            <div className="stat-value">
              {formatDuration(stats?.avg_build_time)}
            </div>
            <div className="stat-subtitle">per run</div>
          </div>

          <div className="stat-card tokens">
            <div className="stat-label">Total Tokens</div>
            <div className="stat-value">
              {(stats?.total_tokens || 0).toLocaleString()}
            </div>
            <div className="stat-subtitle">
              {(stats?.avg_tokens_per_run || 0).toFixed(0)} avg/run
            </div>
          </div>
        </div>

        {/* Timeline Chart */}
        {timeline.length > 0 && (
          <div className="chart-section">
            <h3><TrendingUp size={16} /> Runs Over Time</h3>
            <ResponsiveContainer width="100%" height={250}>
              <LineChart data={timeline}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis 
                  dataKey="date" 
                  tickFormatter={(value) => formatDate(value)}
                  fontSize={12}
                />
                <YAxis fontSize={12} />
                <Tooltip 
                  labelFormatter={(value) => formatDate(value)}
                  contentStyle={{ fontSize: '12px' }}
                />
                <Legend />
                <Line 
                  type="monotone" 
                  dataKey="total_runs" 
                  stroke="#667eea" 
                  strokeWidth={2}
                  name="Total Runs"
                />
                <Line 
                  type="monotone" 
                  dataKey="successful_runs" 
                  stroke="#2ecc71" 
                  strokeWidth={2}
                  name="Successful"
                />
                <Line 
                  type="monotone" 
                  dataKey="failed_runs" 
                  stroke="#e74c3c" 
                  strokeWidth={2}
                  name="Failed"
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        )}

        {/* Success Rate Chart */}
        {timeline.length > 0 && (
          <div className="chart-section">
            <h3><BarChart size={16} /> Success Rate by Day</h3>
            <ResponsiveContainer width="100%" height={200}>
              <RechartsBar data={timeline}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis 
                  dataKey="date" 
                  tickFormatter={(value) => formatDate(value)}
                  fontSize={12}
                />
                <YAxis fontSize={12} />
                <Tooltip 
                  labelFormatter={(value) => formatDate(value)}
                  contentStyle={{ fontSize: '12px' }}
                  formatter={(value) => `${value.toFixed(1)}%`}
                />
                <Bar 
                  dataKey="success_rate" 
                  fill="#667eea" 
                  name="Success Rate (%)"
                />
              </RechartsBar>
            </ResponsiveContainer>
          </div>
        )}

        {/* Token Usage Chart */}
        {timeline.length > 0 && (
          <div className="chart-section">
            <h3><Zap size={16} /> Token Usage</h3>
            <ResponsiveContainer width="100%" height={200}>
              <RechartsBar data={timeline}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis 
                  dataKey="date" 
                  tickFormatter={(value) => formatDate(value)}
                  fontSize={12}
                />
                <YAxis fontSize={12} />
                <Tooltip 
                  labelFormatter={(value) => formatDate(value)}
                  contentStyle={{ fontSize: '12px' }}
                />
                <Bar 
                  dataKey="total_tokens" 
                  fill="#f5576c" 
                  name="Tokens Used"
                />
              </RechartsBar>
            </ResponsiveContainer>
          </div>
        )}

        {/* Recent Runs Table */}
        {recentRuns.length > 0 ? (
          <div className="chart-section">
            <h3><Clock size={16} /> Recent Runs</h3>
            <table className="recent-runs-table">
              <thead>
                <tr>
                  <th>Run ID</th>
                  <th>Status</th>
                  <th>Build Time</th>
                  <th>Test Pass Rate</th>
                  <th>Tokens</th>
                  <th>Timestamp</th>
                </tr>
              </thead>
              <tbody>
                {recentRuns.slice(0, 10).map((run) => (
                  <tr key={run.run_id}>
                    <td title={run.run_id}>
                      {run.run_id.substring(0, 8)}...
                    </td>
                    <td>
                      <span className={`status-badge ${run.status}`}>
                        {run.status}
                      </span>
                    </td>
                    <td>{formatDuration(run.build_time)}</td>
                    <td>
                      {run.test_pass_rate ? `${run.test_pass_rate.toFixed(1)}%` : 'N/A'}
                    </td>
                    <td>{run.token_usage?.toLocaleString() || 0}</td>
                    <td>{formatDateTime(run.timestamp)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="empty-state">
            <Activity size={48} />
            <p>No analytics data yet. Run some agent tasks to see analytics!</p>
          </div>
        )}
      </div>
    </div>
  );
}

export default AnalyticsPanel;
