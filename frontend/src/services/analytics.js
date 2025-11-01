
import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export const analyticsService = {
  /**
   * Get analytics runs with optional filters
   */
  async getRuns(params = {}) {
    const { startDate, endDate, status, limit = 100 } = params;
    const queryParams = new URLSearchParams();
    
    if (startDate) queryParams.append('start_date', startDate);
    if (endDate) queryParams.append('end_date', endDate);
    if (status) queryParams.append('status', status);
    queryParams.append('limit', limit);
    
    const response = await axios.get(`${API_BASE_URL}/api/analytics/runs?${queryParams}`);
    return response.data;
  },

  /**
   * Get aggregate statistics
   */
  async getStats(startDate = null, endDate = null) {
    const queryParams = new URLSearchParams();
    if (startDate) queryParams.append('start_date', startDate);
    if (endDate) queryParams.append('end_date', endDate);
    
    const response = await axios.get(`${API_BASE_URL}/api/analytics/stats?${queryParams}`);
    return response.data;
  },

  /**
   * Get recent stats (last N days)
   */
  async getRecentStats(days = 7) {
    const response = await axios.get(`${API_BASE_URL}/api/analytics/stats/recent?days=${days}`);
    return response.data;
  },

  /**
   * Get timeline data for charts
   */
  async getTimeline(days = 30, groupBy = 'day') {
    const response = await axios.get(
      `${API_BASE_URL}/api/analytics/timeline?days=${days}&group_by=${groupBy}`
    );
    return response.data;
  },

  /**
   * Prune old analytics data
   */
  async pruneOldData(days = 30) {
    const response = await axios.delete(`${API_BASE_URL}/api/analytics/prune?days=${days}`);
    return response.data;
  }
};
