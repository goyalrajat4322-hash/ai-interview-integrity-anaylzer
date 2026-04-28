import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { UserPlus, Mail, Lock, User, ShieldCheck } from 'lucide-react';

const Register = () => {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleRegister = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      const response = await fetch('http://localhost:8000/api/auth/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, email, password }),
      });

      const data = await response.json();

      if (response.ok) {
        navigate('/login');
      } else {
        setError(data.detail || 'Failed to register');
      }
    } catch (err) {
      setError('Network error. Is the server running?');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={containerStyle}>
      {/* Background orbs */}
      <div style={{ ...orbStyle, top: '-20%', left: '-10%', background: 'rgba(99, 102, 241, 0.15)' }} />
      <div style={{ ...orbStyle, bottom: '-20%', right: '-10%', background: 'rgba(59, 130, 246, 0.15)' }} />

      <div style={cardWrapperStyle}>
        
        {/* Header */}
        <div style={headerStyle}>
          <div style={iconWrapperStyle}>
            <ShieldCheck size={32} color="#818CF8" />
          </div>
          <h1 style={titleStyle}>Create Account</h1>
          <p style={subtitleStyle}>Join to start tracking interview integrity</p>
        </div>

        {/* Card */}
        <div style={cardStyle}>
          <div style={cardGlowStyle} />
          
          {error && (
            <div style={errorBannerStyle}>
              <div style={errorDotStyle} />
              <p style={{ margin: 0, fontSize: '14px', fontWeight: 500 }}>{error}</p>
            </div>
          )}

          <form onSubmit={handleRegister} style={formStyle}>
            <div style={inputGroupStyle}>
              <label style={labelStyle}>Full Name</label>
              <div style={inputWrapperStyle}>
                <div style={inputIconStyle}>
                  <User size={20} />
                </div>
                <input
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  style={inputElementStyle}
                  placeholder="John Doe"
                  required
                />
              </div>
            </div>

            <div style={inputGroupStyle}>
              <label style={labelStyle}>Email</label>
              <div style={inputWrapperStyle}>
                <div style={inputIconStyle}>
                  <Mail size={20} />
                </div>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  style={inputElementStyle}
                  placeholder="name@company.com"
                  required
                />
              </div>
            </div>

            <div style={inputGroupStyle}>
              <label style={labelStyle}>Password</label>
              <div style={inputWrapperStyle}>
                <div style={inputIconStyle}>
                  <Lock size={20} />
                </div>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  style={inputElementStyle}
                  placeholder="••••••••"
                  required
                  minLength={6}
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              style={{ ...submitButtonStyle, opacity: loading ? 0.7 : 1, cursor: loading ? 'not-allowed' : 'pointer' }}
              onMouseOver={(e) => { if(!loading) e.currentTarget.style.background = 'linear-gradient(135deg, #4F46E5 0%, #2563EB 100%)'; }}
              onMouseOut={(e) => { if(!loading) e.currentTarget.style.background = 'rgba(255, 255, 255, 0.05)'; }}
            >
              <div style={buttonContentStyle}>
                {loading ? 'Creating account...' : (
                  <>Create Account <UserPlus size={18} style={{ marginLeft: '8px' }} /></>
                )}
              </div>
            </button>
          </form>
        </div>

        <p style={footerTextStyle}>
          Already have an account?{' '}
          <Link to="/login" style={footerLinkStyle}>
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
};

// ─── STYLES ─────────────────────────────────────────

const containerStyle = {
  minHeight: '100vh',
  backgroundColor: '#050508',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  padding: '20px',
  position: 'relative',
  overflow: 'hidden',
  fontFamily: 'Inter, sans-serif'
};

const orbStyle = {
  position: 'absolute',
  width: '50vw',
  height: '50vh',
  borderRadius: '50%',
  filter: 'blur(120px)',
  pointerEvents: 'none',
  mixBlendMode: 'screen',
};

const cardWrapperStyle = {
  maxWidth: '420px',
  width: '100%',
  position: 'relative',
  zIndex: 10,
};

const headerStyle = {
  textAlign: 'center',
  marginBottom: '40px',
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center'
};

const iconWrapperStyle = {
  display: 'inline-flex',
  alignItems: 'center',
  justifyContent: 'center',
  width: '64px',
  height: '64px',
  borderRadius: '16px',
  background: 'linear-gradient(135deg, rgba(79, 70, 229, 0.2), rgba(59, 130, 246, 0.2))',
  border: '1px solid rgba(255, 255, 255, 0.1)',
  boxShadow: '0 0 40px rgba(79, 70, 229, 0.15)',
  marginBottom: '24px',
  backdropFilter: 'blur(12px)',
};

const titleStyle = {
  fontSize: '32px',
  fontWeight: 800,
  margin: '0 0 12px 0',
  background: 'linear-gradient(to right, #ffffff, rgba(255,255,255,0.7))',
  WebkitBackgroundClip: 'text',
  WebkitTextFillColor: 'transparent',
  letterSpacing: '-0.02em'
};

const subtitleStyle = {
  fontSize: '14px',
  fontWeight: 500,
  color: 'rgba(165, 180, 252, 0.6)',
  margin: 0
};

const cardStyle = {
  backgroundColor: 'rgba(10, 10, 16, 0.8)',
  backdropFilter: 'blur(24px)',
  WebkitBackdropFilter: 'blur(24px)',
  borderRadius: '24px',
  border: '1px solid rgba(255, 255, 255, 0.05)',
  boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.5)',
  padding: '32px',
  position: 'relative',
  overflow: 'hidden'
};

const cardGlowStyle = {
  position: 'absolute',
  top: 0,
  left: 0,
  right: 0,
  height: '1px',
  background: 'linear-gradient(90deg, transparent, rgba(99, 102, 241, 0.5), transparent)'
};

const errorBannerStyle = {
  marginBottom: '24px',
  padding: '16px',
  borderRadius: '12px',
  backgroundColor: 'rgba(239, 68, 68, 0.1)',
  border: '1px solid rgba(239, 68, 68, 0.2)',
  display: 'flex',
  alignItems: 'center',
  gap: '12px',
  color: '#F87171'
};

const errorDotStyle = {
  width: '6px',
  height: '6px',
  borderRadius: '50%',
  backgroundColor: '#F87171',
  boxShadow: '0 0 8px #F87171'
};

const formStyle = {
  display: 'flex',
  flexDirection: 'column',
  gap: '20px'
};

const inputGroupStyle = {
  display: 'flex',
  flexDirection: 'column',
  gap: '6px'
};

const labelStyle = {
  fontSize: '12px',
  fontWeight: 600,
  color: 'rgba(165, 180, 252, 0.5)',
  textTransform: 'uppercase',
  letterSpacing: '0.05em',
  marginLeft: '4px'
};

const inputWrapperStyle = {
  position: 'relative',
  display: 'flex',
  alignItems: 'center'
};

const inputIconStyle = {
  position: 'absolute',
  left: '16px',
  color: 'rgba(255, 255, 255, 0.3)',
  pointerEvents: 'none',
  display: 'flex'
};

const inputElementStyle = {
  width: '100%',
  backgroundColor: 'rgba(0, 0, 0, 0.4)',
  border: '1px solid rgba(255, 255, 255, 0.1)',
  borderRadius: '12px',
  padding: '14px 16px 14px 44px',
  color: '#ffffff',
  fontSize: '15px',
  outline: 'none',
  transition: 'all 0.2s ease',
  boxShadow: 'inset 0 2px 4px rgba(0,0,0,0.1)'
};

const submitButtonStyle = {
  width: '100%',
  backgroundColor: 'rgba(255, 255, 255, 0.05)',
  border: '1px solid rgba(255, 255, 255, 0.1)',
  color: '#ffffff',
  fontWeight: 600,
  padding: '14px',
  borderRadius: '12px',
  marginTop: '12px',
  transition: 'all 0.3s ease',
  position: 'relative',
  overflow: 'hidden',
  boxShadow: '0 0 20px rgba(255, 255, 255, 0.02)'
};

const buttonContentStyle = {
  position: 'relative',
  zIndex: 10,
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center'
};

const footerTextStyle = {
  marginTop: '32px',
  textAlign: 'center',
  fontSize: '14px',
  fontWeight: 500,
  color: 'rgba(165, 180, 252, 0.4)'
};

const footerLinkStyle = {
  color: '#818CF8',
  textDecoration: 'none',
  borderBottom: '1px solid rgba(129, 140, 248, 0.3)',
  paddingBottom: '2px',
  transition: 'border-color 0.2s ease'
};

export default Register;
