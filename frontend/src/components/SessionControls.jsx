import React, { useState } from 'react';

export default function SessionControls({ isConnected, sessionId, onStart, onStop }) {
  const [candidateName, setCandidateName] = useState('');
  const isActive = !!sessionId;

  const handleStart = () => {
    onStart(candidateName || 'Unknown Candidate');
  };

  return (
    <div style={containerStyle}>
      {!isActive ? (
        /* ── Start Session Form ── */
        <div style={formStyle}>
          <input
            id="candidate-name-input"
            type="text"
            placeholder="Enter candidate name..."
            value={candidateName}
            onChange={(e) => setCandidateName(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleStart()}
            style={inputStyle}
            disabled={!isConnected}
          />
          <button
            id="start-session-btn"
            onClick={handleStart}
            disabled={!isConnected}
            style={{
              ...buttonStyle,
              background: isConnected ? 'var(--accent-gradient)' : 'rgba(255,255,255,0.1)',
              cursor: isConnected ? 'pointer' : 'not-allowed',
              opacity: isConnected ? 1 : 0.5,
            }}
          >
            <span style={{ fontSize: '16px' }}>▶</span>
            Start Analysis
          </button>
        </div>
      ) : (
        /* ── Active Session Controls ── */
        <div style={activeStyle}>
          <div style={activeInfoStyle}>
            <span style={pulsingDot} />
            <span style={{ fontSize: '13px', fontWeight: 600 }}>
              Analysis in Progress
            </span>
          </div>
          <button
            id="stop-session-btn"
            onClick={onStop}
            style={stopButtonStyle}
          >
            <span style={{ fontSize: '14px' }}>⏹</span>
            End Session
          </button>
        </div>
      )}
    </div>
  );
}

// ── Styles ──
const containerStyle = {
  padding: '16px',
  background: 'var(--bg-card)',
  border: '1px solid var(--border-subtle)',
  borderRadius: 'var(--radius-lg)',
};

const formStyle = {
  display: 'flex',
  gap: '10px',
};

const inputStyle = {
  flex: 1,
  padding: '10px 14px',
  borderRadius: 'var(--radius-sm)',
  border: '1px solid var(--border-subtle)',
  background: 'rgba(255,255,255,0.04)',
  color: 'var(--text-primary)',
  fontSize: '14px',
  fontFamily: 'var(--font-family)',
  outline: 'none',
  transition: 'border-color var(--transition-fast)',
};

const buttonStyle = {
  display: 'flex',
  alignItems: 'center',
  gap: '8px',
  padding: '10px 20px',
  borderRadius: 'var(--radius-sm)',
  border: 'none',
  color: '#fff',
  fontSize: '14px',
  fontWeight: 600,
  fontFamily: 'var(--font-family)',
  transition: 'all var(--transition-fast)',
  boxShadow: 'var(--accent-glow)',
  whiteSpace: 'nowrap',
};

const activeStyle = {
  display: 'flex',
  justifyContent: 'space-between',
  alignItems: 'center',
};

const activeInfoStyle = {
  display: 'flex',
  alignItems: 'center',
  gap: '10px',
};

const pulsingDot = {
  width: '10px',
  height: '10px',
  borderRadius: '50%',
  background: '#EF4444',
  boxShadow: '0 0 10px rgba(239, 68, 68, 0.6)',
  animation: 'pulse-glow 1.5s infinite',
};

const stopButtonStyle = {
  display: 'flex',
  alignItems: 'center',
  gap: '6px',
  padding: '8px 16px',
  borderRadius: 'var(--radius-sm)',
  border: '1px solid rgba(239, 68, 68, 0.3)',
  background: 'rgba(239, 68, 68, 0.1)',
  color: 'var(--risk-high)',
  fontSize: '13px',
  fontWeight: 600,
  fontFamily: 'var(--font-family)',
  cursor: 'pointer',
  transition: 'all var(--transition-fast)',
};
