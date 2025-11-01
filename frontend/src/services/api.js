
import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

export const conversationsAPI = {
  getAll: async () => {
    const response = await api.get('/api/conversations/')
    return response.data
  },

  getById: async (id) => {
    const response = await api.get(`/api/conversations/${id}`)
    return response.data
  },

  create: async (data) => {
    const response = await api.post('/api/conversations/', data)
    return response.data
  },

  update: async (id, data) => {
    const response = await api.put(`/api/conversations/${id}`, data)
    return response.data
  },

  delete: async (id) => {
    const response = await api.delete(`/api/conversations/${id}`)
    return response.data
  },
}

export const chatAPI = {
  sendMessage: async (conversationId, message) => {
    const response = await api.post('/api/chat/', {
      conversation_id: conversationId,
      message,
    })
    return response.data
  },
}

export const runsAPI = {
  start: async (prompt, files = null) => {
    const response = await api.post('/api/runs/', {
      prompt,
      files
    })
    return response.data
  },

  get: async (runId) => {
    const response = await api.get(`/api/runs/${runId}`)
    return response.data
  },

  approve: async (runId, approved) => {
    const response = await api.post(`/api/runs/${runId}/approve`, {
      approved
    })
    return response.data
  },

  cancel: async (runId) => {
    const response = await api.post(`/api/runs/${runId}/cancel`)
    return response.data
  },

  getLogs: async (runId) => {
    const response = await api.get(`/api/runs/${runId}/logs`)
    return response.data
  },

  // Server-Sent Events stream - returns EventSource
  streamLogs: (runId) => {
    return new EventSource(`${API_BASE_URL}/api/runs/${runId}/stream`)
  }
}

export const filesAPI = {
  getTree: async () => {
    const response = await api.get('/api/files/')
    return response.data
  },

  getContent: async (filePath) => {
    const response = await api.get(`/api/files/${filePath}`)
    return response.data
  },

  updateContent: async (filePath, content) => {
    const response = await api.put(`/api/files/${filePath}`, {
      content
    })
    return response.data
  }
}

export default api
