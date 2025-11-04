import React, { useState, useEffect } from 'react'
import PendingRequests from './PendingRequests'
import KnowledgeBase from './KnowledgeBase'
import { api } from '../api'

export default function Dashboard() {
  const [stats, setStats] = useState(null)
  const [tab, setTab] = useState('pending') // pending, history, kb
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadStats()
    const interval = setInterval(loadStats, 5000)
    return () => clearInterval(interval)
  }, [])

  const loadStats = async () => {
    try {
      const response = await api.getStats()
      setStats(response.data)
      setLoading(false)
    } catch (err) {
      console.error('Failed to load stats:', err)
    }
  }

  if (loading) {
    return <div className="loading">Loading...</div>
  }

  return (
    <div className="dashboard">
      <div className="stats-grid">
        <div className="stat-card">
          <h3>📞 Pending</h3>
          <div className="value">{stats?.pending_requests || 0}</div>
        </div>
        <div className="stat-card">
          <h3>✅ Resolved</h3>
          <div className="value">{stats?.resolved_requests || 0}</div>
        </div>
        <div className="stat-card">
          <h3>⏰ Timeout</h3>
          <div className="value">{stats?.timeout_requests || 0}</div>
        </div>
        <div className="stat-card">
          <h3>⏱️ Avg Response</h3>
          <div className="value">{stats?.avg_response_time_seconds || 0}s</div>
        </div>
        <div className="stat-card">
          <h3>📚 KB Size</h3>
          <div className="value">{stats?.knowledge_base_size || 0}</div>
        </div>
      </div>

      <div className="tabs">
        <button
          className={tab === 'pending' ? 'active' : ''}
          onClick={() => setTab('pending')}
        >
          📞 Pending Requests
        </button>
        <button
          className={tab === 'history' ? 'active' : ''}
          onClick={() => setTab('history')}
        >
          📋 History
        </button>
        <button
          className={tab === 'kb' ? 'active' : ''}
          onClick={() => setTab('kb')}
        >
          📚 Knowledge Base
        </button>
      </div>

      {tab === 'pending' && <PendingRequests onAnswered={loadStats} />}
      {tab === 'history' && <HistoryTab />}
      {tab === 'kb' && <KnowledgeBase onAdded={loadStats} />}
    </div>
  )
}

function HistoryTab() {
  const [requests, setRequests] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadHistory()
  }, [])

  const loadHistory = async () => {
    try {
      const response = await api.getRequestHistory()
      setRequests(response.data)
      setLoading(false)
    } catch (err) {
      console.error('Failed to load history:', err)
    }
  }

  if (loading) return <div className="loading">Loading...</div>

  return (
    <div className="content-panel">
      <h2>Request History</h2>
      {requests.length === 0 ? (
        <p>No requests yet</p>
      ) : (
        <table className="requests-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Question</th>
              <th>Status</th>
              <th>Created</th>
            </tr>
          </thead>
          <tbody>
            {requests.map((req) => (
              <tr key={req.id}>
                <td>#{req.id}</td>
                <td>{req.question}</td>
                <td>
                  <span className={`badge badge-${req.status}`}>
                    {req.status}
                  </span>
                </td>
                <td>{new Date(req.created_at).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  )
}
