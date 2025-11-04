import axios from 'axios'

const API_BASE = 'http://localhost:8000/api'

console.log('API Base URL:', API_BASE)

export const api = {
  getToken: (room, username) => {
    console.log('Calling getToken with:', { room, username })
    return axios.post(`${API_BASE}/token`, { room, username })
  },

  getPendingRequests: () =>
    axios.get(`${API_BASE}/requests/pending`),

  getResolvedRequests: () =>
    axios.get(`${API_BASE}/requests/resolved`),

  getRequestHistory: () =>
    axios.get(`${API_BASE}/requests/history`),

  answerRequest: (requestId, answer, integrateKb, kbCategory, kbKey) =>
    axios.post(`${API_BASE}/requests/${requestId}/answer`, {
      answer,
      integrate_kb: integrateKb,
      kb_category: kbCategory,
      kb_key: kbKey,
    }),

  getKnowledgeBase: () =>
    axios.get(`${API_BASE}/knowledge-base`),

  addKbEntry: (category, key, value) =>
    axios.post(`${API_BASE}/knowledge-base/add`, {
      category,
      key,
      value,
    }),

  getStats: () =>
    axios.get(`${API_BASE}/stats`),

  health: () =>
    axios.get(`${API_BASE}/health`),
}
