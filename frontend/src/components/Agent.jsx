import React, { useState } from 'react'
import { 
  AudioConference,
  LiveKitRoom,
  RoomAudioRenderer,
  useRoomContext,
} from '@livekit/components-react'
import '@livekit/components-styles'
import { api } from '../api'

function RoomContent() {
  const room = useRoomContext()
  const [agentParticipant, setAgentParticipant] = useState(null)

  React.useEffect(() => {
    if (!room) return

    const handleParticipantConnected = (participant) => {
      console.log('Participant connected:', participant.identity, participant.kind)
      // Agent appears as kind === 'agent'
      if (participant.kind === 'agent') {
        setAgentParticipant(participant)
        console.log('Agent connected!')
      }
    }

    const handleParticipantDisconnected = (participant) => {
      if (participant === agentParticipant) {
        setAgentParticipant(null)
      }
    }

    room.on('participantConnected', handleParticipantConnected)
    room.on('participantDisconnected', handleParticipantDisconnected)

    // Check if agent is already in room
    for (const participant of Array.from(room.remoteParticipants.values())) {
      if (participant.kind === 'agent') {
        setAgentParticipant(participant)
      }
    }

    return () => {
      room.off('participantConnected', handleParticipantConnected)
      room.off('participantDisconnected', handleParticipantDisconnected)
    }
  }, [room, agentParticipant])

  return (
    <>
      <div style={{ marginBottom: '10px', padding: '10px', background: '#f0f0f0', borderRadius: '5px' }}>
        {agentParticipant ? (
          <p style={{ color: '#22c55e', fontWeight: 'bold' }}>Agent connected and ready!</p>
        ) : (
          <p style={{ color: '#f97316', fontWeight: 'bold' }}>Waiting for agent to connect...</p>
        )}
      </div>
      <AudioConference
        userCanSetDisplayName={false}
        chatMessageFormatter={(message) => message}
      />
      <RoomAudioRenderer />
    </>
  )
}

export default function Agent() {
  const [token, setToken] = useState(null)
  const [room, setRoom] = useState(`test-${Date.now()}`)
  const [username, setUsername] = useState(`user-${Date.now()}`)
  const [connecting, setConnecting] = useState(false)
  const [error, setError] = useState(null)
  const [serverUrl, setServerUrl] = useState(null)

  const handleConnect = async () => {
    try {
      setConnecting(true)
      setError(null)

      if (!room.trim() || !username.trim()) {
        setError('Please enter both room name and username')
        setConnecting(false)
        return
      }

      console.log('Requesting token for room:', room)
      const response = await api.getToken(room, username)

      if (response.data.accessToken) {
        setToken(response.data.accessToken)
        setServerUrl(import.meta.env.VITE_LIVEKIT_URL || 'wss://frontdesk-project-degvet60.livekit.cloud')
        console.log('Token received!')
      }
    } catch (err) {
      console.error('Error:', err)
      setError('Failed: ' + (err.response?.data?.detail || err.message))
      setConnecting(false)
    }
  }

  if (!token) {
    return (
      <div className="agent-login">
        <div className="login-box">
          <h1>🎤 AI Voice Agent</h1>

          <div className="form-group">
            <label>Your Name</label>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="Enter your name"
              disabled={connecting}
            />
          </div>

          <div className="form-group">
            <label>Room Name</label>
            <input
              type="text"
              value={room}
              onChange={(e) => setRoom(e.target.value)}
              placeholder="Enter room name"
              disabled={connecting}
            />
          </div>

          {error && <div className="error-message">{error}</div>}

          <button
            onClick={handleConnect}
            disabled={connecting}
            className="connect-btn"
          >
            {connecting ? 'Connecting...' : 'Connect to Agent'}
          </button>

          <div className="instructions">
            <h3>📋 Instructions:</h3>
            <ul>
              <li>1. Enter your name</li>
              <li>2. Enter a room name (e.g., "test-room")</li>
              <li>3. Click "Connect to Agent"</li>
              <li>4. Allow microphone access</li>
              <li>5. Wait for agent to appear</li>
              <li>6. Speak naturally with the agent!</li>
            </ul>
            <br />
            <h4>Try these questions:</h4>
            <ul>
              <li>"What are your hours?"</li>
              <li>"What services do you offer?"</li>
              <li>"Do you have spa packages?"</li>
            </ul>
          </div>
        </div>
      </div>
    )
  }

  return (
    <LiveKitRoom
      token={token}
      serverUrl={serverUrl}
      connect={true}
      audio={true}
      video={false}
      onDisconnected={() => setToken(null)}
      className="agent-room"
    >
      <RoomContent />
    </LiveKitRoom>
  )
}
