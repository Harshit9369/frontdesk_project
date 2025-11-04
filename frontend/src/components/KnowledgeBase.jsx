import React, { useState, useEffect } from 'react'
import { api } from '../api'

export default function KnowledgeBase({ onAdded }) {
  const [kb, setKb] = useState({})
  const [loading, setLoading] = useState(true)
  const [showAdd, setShowAdd] = useState(false)
  const [newEntry, setNewEntry] = useState({
    category: 'business_info',
    key: '',
    value: ''
  })

  useEffect(() => {
    loadKb()
  }, [])

  const loadKb = async () => {
    try {
      const response = await api.getKnowledgeBase()
      setKb(response.data)
      setLoading(false)
    } catch (err) {
      console.error('Failed to load KB:', err)
    }
  }

  const handleAdd = async () => {
    if (!newEntry.key.trim() || !newEntry.value.trim()) {
      alert('Please fill all fields')
      return
    }

    try {
      await api.addKbEntry(newEntry.category, newEntry.key, newEntry.value)
      setNewEntry({ category: 'business_info', key: '', value: '' })
      setShowAdd(false)
      loadKb()
      onAdded()
      alert('✅ KB entry added!')
    } catch (err) {
      alert('❌ Failed: ' + err.message)
    }
  }

  if (loading) return <div className="loading">Loading...</div>

  const categories = Object.keys(kb)

  return (
    <div className="content-panel">
      <div className="kb-header">
        <h2>📚 Knowledge Base</h2>
        <button
          className="btn-primary"
          onClick={() => setShowAdd(!showAdd)}
        >
          {showAdd ? 'Cancel' : '➕ Add Entry'}
        </button>
      </div>

      {showAdd && (
        <div className="add-form">
          <div className="form-group">
            <label>Category</label>
            <select
              value={newEntry.category}
              onChange={(e) => setNewEntry({...newEntry, category: e.target.value})}
            >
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
              value={newEntry.key}
              onChange={(e) => setNewEntry({...newEntry, key: e.target.value})}
              placeholder="e.g., spa_packages"
            />
          </div>

          <div className="form-group">
            <label>Value</label>
            <textarea
              value={newEntry.value}
              onChange={(e) => setNewEntry({...newEntry, value: e.target.value})}
              placeholder="The answer or information"
              rows="3"
            />
          </div>

          <button className="btn-primary" onClick={handleAdd}>
            Add Entry
          </button>
        </div>
      )}

      <div className="kb-container">
        {categories.map((category) => (
          <div key={category} className="kb-category">
            <h3>{category.replace('_', ' ').toUpperCase()}</h3>
            <table className="kb-table">
              <thead>
                <tr>
                  <th>Key</th>
                  <th>Value</th>
                  <th>Usage</th>
                </tr>
              </thead>
              <tbody>
                {kb[category].map((entry, idx) => (
                  <tr key={idx}>
                    <td><code>{entry.key}</code></td>
                    <td>{entry.value}</td>
                    <td>{entry.usage_count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ))}
      </div>
    </div>
  )
}
