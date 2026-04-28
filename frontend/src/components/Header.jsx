import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { History, LogOut } from 'lucide-react';

const headerStyle = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'space-between',
  padding: '16px 32px',
  borderBottom: '1px solid var(--border-subtle)',
  background: 'rgba(7, 8, 15, 0.8)',
  backdropFilter: 'blur(20px)',
  position: 'sticky',
  top: 0,
  zIndex: 100,
};

const logoArea = {
  display: 'flex',
  alignItems: 'center',
  gap: '12px',
};

const logoIcon = {
  width: '36px',
  height: '36px',
  borderRadius: '10px',
  background: 'var(--accent-gradient)',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  fontSize: '18px',
  fontWeight: 700,
  color: '#fff',
  boxShadow: 'var(--accent-glow)',
};

const titleStyle = {
  fontSize: '18px',
  fontWeight: 700,
  letterSpacing: '-0.02em',
};

const subtitleStyle = {
  fontSize: '12px',
  color: 'var(--text-muted)',
  letterSpacing: '0.08em',
  textTransform: 'uppercase',
};

const statusArea = {
  display: 'flex',
  alignItems: 'center',
  gap: '16px',
};

export default function Header({ isConnected, sessionId }) {
  const navigate = useNavigate();

  const handleLogout = () => {
    localStorage.removeItem('token');
    navigate('/login');
  };

  return (
    <header style={headerStyle}>
      <div style={logoArea}>
        <div style={logoIcon}>AI</div>
        <div>
          <div style={titleStyle}>
            <span className="gradient-text">Interview Integrity</span> Analyzer
          </div>
          <div style={subtitleStyle}>Real-time AI-Powered Analysis</div>
        </div>
      </div>
      <div style={statusArea}>
        {sessionId && (
          <span style={{
            fontSize: '12px',
            color: 'var(--text-secondary)',
            fontFamily: 'var(--font-mono)',
            background: 'rgba(255,255,255,0.05)',
            padding: '4px 10px',
            borderRadius: '6px',
          }}>
            Session: {sessionId}
          </span>
        )}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '6px',
          fontSize: '13px',
          color: isConnected ? 'var(--risk-low)' : 'var(--risk-high)',
        }}>
          <span style={{
            width: '8px',
            height: '8px',
            borderRadius: '50%',
            background: isConnected ? 'var(--risk-low)' : 'var(--risk-high)',
            boxShadow: isConnected
              ? '0 0 8px rgba(16, 185, 129, 0.5)'
              : '0 0 8px rgba(239, 68, 68, 0.5)',
            animation: isConnected ? 'none' : 'pulse-glow 2s infinite',
          }} />
          {isConnected ? 'Connected' : 'Disconnected'}
        </div>
        
        <div style={{ width: '1px', height: '24px', background: 'var(--border-subtle)', margin: '0 8px' }} />
        
        <Link 
          to="/history" 
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-white/70 hover:text-white hover:bg-white/5 transition-colors text-sm font-medium"
          style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '13px', color: 'var(--text-secondary)', textDecoration: 'none' }}
        >
          <History size={16} />
          History
        </Link>
        <button 
          onClick={handleLogout}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-white/70 hover:text-red-400 hover:bg-red-400/10 transition-colors text-sm font-medium"
          style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '13px', color: 'var(--text-secondary)', background: 'transparent', border: 'none', cursor: 'pointer' }}
        >
          <LogOut size={16} />
          Logout
        </button>
      </div>
    </header>
  );
}
