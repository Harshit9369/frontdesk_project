import React, { useState, useEffect } from 'react'
import { api } from '../api'

export default function PendingRequests({ onAnswered }) {
  const [requests, setRequests] = useState([])
  const [loading, setLoading] = useState(true)
  const [answering, setAnswering] = useState(null)
  const [answer, setAnswer] = useState('')
  const [integrate, setIntegrate] = useState(false)
  const [category, setCategory] = useState('business_info')
  const [key, setKey] = useState('')

  useEffect(() => {
    loadRequests()
    const interval = setInterval(loadRequests, 3000)
    return () => clearInterval(interval)
  }, [])

  const loadRequests = async () => {
    try {
      const response = await api.getPendingRequests()
      setRequests(response.data)
      setLoading(false)
    } catch (err) {
      console.error('Failed to load requests:', err)
    }
  }

  const handleAnswer = async (requestId) => {
    if (!answer.trim()) {
      alert('Please enter an answer')
      return
    }

    try {
      await api.answerRequest(
        requestId,
        answer,
        integrate,
        integrate ? category : null,
        integrate ? key : null
      )
      
      setAnswer('')
      setIntegrate(false)
      setCategory('business_info')
      setKey('')
      setAnswering(null)
      
      loadRequests()
      onAnswered()
      
      alert('✅ Answer sent and customer will be notified!')
    } catch (err) {
      alert('❌ Failed to answer: ' + err.message)
    }
  }

  if (loading) return <div className="loading">Loading...</div>

  if (requests.length === 0) {
    return (
      <div className="content-panel">
        <h2>Pending Requests</h2>
        <div className="success-message">✅ No pending requests!</div>
      </div>
    )
  }

  return (
    <div className="content-panel">
      <h2>📞 Pending Help Requests ({requests.length})</h2>

      {answering !== null ? (
        <div className="answer-form">
          <div className="form-header">
            <h3>Answering Request #{answering}</h3>
            <p>
              <strong>Q:</strong> {requests.find(r => r.id === answering)?.question}
            </p>
          </div>

          <div className="form-group">
            <label>Your Answer</label>
            <textarea
              value={answer}
              onChange={(e) => setAnswer(e.target.value)}
              placeholder="Provide your answer..."
              rows="4"
            />
          </div>

          <div className="form-group checkbox">
            <input
              type="checkbox"
              checked={integrate}
              onChange={(e) => setIntegrate(e.target.checked)}
              id="integrate"
            />
            <label htmlFor="integrate">Add to Knowledge Base</label>
          </div>

          {integrate && (
            <>
              <div className="form-group">
                <label>Category</label>
                <select value={category} onChange={(e) => setCategory(e.target.value)}>
                  <option value="business_info">Business Info</option>
                  <option value="services">Services</option>
                  <option value="appointments_policy">Appointments Policy</option>
                  <option value="other">Other</option>
                </select>
              </div>

              <div className="form-group">
                <label>Key</label>
                <input
                  type="text"
                  value={key}
                  onChange={(e) => setKey(e.target.value)}
                  placeholder="e.g., spa_packages"
                />
              </div>
            </>
          )}

          <div className="button-group">
            <button
              className="btn-primary"
              onClick={() => handleAnswer(answering)}
            >
              ✅ Send Answer
            </button>
            <button
              className="btn-secondary"
              onClick={() => setAnswering(null)}
            >
              Cancel
            </button>
          </div>
        </div>
      ) : (
        <table className="requests-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Question</th>
              <th>Customer</th>
              <th>Priority</th>
              <th>Created</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {requests.map((req) => (
              <tr key={req.id}>
                <td>#{req.id}</td>
                <td>{req.question}</td>
                <td><code>{req.participant_id}</code></td>
                <td>
                  <span className={`badge badge-${req.status}`}>
                    {req.status}
                  </span>
                </td>
                <td>{new Date(req.created_at).toLocaleString()}</td>
                <td>
                  <button
                    className="btn-small"
                    onClick={() => setAnswering(req.id)}
                  >
                    Answer
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  )
}
