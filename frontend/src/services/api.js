
import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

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

export default api
