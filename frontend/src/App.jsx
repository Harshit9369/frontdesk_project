import React, { useState } from 'react'
import Agent from './components/Agent'
import Dashboard from './components/Dashboard'
import './styles.css'

export default function App() {
  const [view, setView] = useState('agent') // 'agent' or 'dashboard'

  return (
    <div className="app">
      <nav className="navbar">
        <h1>🏛️ Luxe Salon AI Receptionist</h1>
        <div className="nav-buttons">
          <button 
            className={view === 'agent' ? 'active' : ''}
            onClick={() => setView('agent')}
          >
            📞 Voice Agent
          </button>
          <button 
            className={view === 'dashboard' ? 'active' : ''}
            onClick={() => setView('dashboard')}
          >
            📊 Supervisor Dashboard
          </button>
        </div>
      </nav>

      <div className="container">
        {view === 'agent' ? <Agent /> : <Dashboard />}
      </div>
    </div>
  )
}
