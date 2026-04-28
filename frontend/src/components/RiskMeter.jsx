import React, { useMemo } from 'react';

const RADIUS = 80;
const STROKE = 10;
const CIRCUMFERENCE = 2 * Math.PI * RADIUS;

export default function RiskMeter({ score = 0, riskLevel = 'low', confidence = 0, breakdown = {} }) {
  const clampedScore = Math.min(100, Math.max(0, score));
  const dashOffset = CIRCUMFERENCE - (clampedScore / 100) * CIRCUMFERENCE;

  const color = useMemo(() => {
    if (clampedScore < 20) return 'var(--risk-low)';
    if (clampedScore < 45) return 'var(--risk-medium)';
    if (clampedScore < 70) return 'var(--risk-high)';
    return 'var(--risk-critical)';
  }, [clampedScore]);

  const glowColor = useMemo(() => {
    if (clampedScore < 20) return 'rgba(16, 185, 129, 0.3)';
    if (clampedScore < 45) return 'rgba(245, 158, 11, 0.3)';
    if (clampedScore < 70) return 'rgba(239, 68, 68, 0.3)';
    return 'rgba(220, 0, 0, 0.4)';
  }, [clampedScore]);

  const breakdownEntries = Object.entries(breakdown).filter(([, v]) => v > 0);

  return (
    <div style={containerStyle}>
      <div style={headerStyle}>
        <span style={{ fontSize: '12px', fontWeight: 600, letterSpacing: '0.1em', textTransform: 'uppercase', color: 'var(--text-secondary)' }}>
          Risk Assessment
        </span>
        <span style={{
          fontSize: '11px',
          padding: '2px 8px',
          borderRadius: '4px',
          background: `${color}20`,
          color: color,
          fontWeight: 600,
          textTransform: 'uppercase',
        }}>
          {riskLevel}
        </span>
      </div>

      {/* Circular Gauge */}
      <div style={gaugeContainerStyle}>
        <svg width="200" height="200" viewBox="0 0 200 200" style={{ filter: `drop-shadow(0 0 12px ${glowColor})` }}>
          {/* Background ring */}
          <circle
            cx="100" cy="100" r={RADIUS}
            fill="none"
            stroke="rgba(255,255,255,0.06)"
            strokeWidth={STROKE}
          />
          {/* Score arc */}
          <circle
            cx="100" cy="100" r={RADIUS}
            fill="none"
            stroke={color}
            strokeWidth={STROKE}
            strokeLinecap="round"
            strokeDasharray={CIRCUMFERENCE}
            strokeDashoffset={dashOffset}
            transform="rotate(-90 100 100)"
            style={{ transition: 'stroke-dashoffset 0.6s cubic-bezier(0.4, 0, 0.2, 1), stroke 0.3s ease' }}
          />
          {/* Score text */}
          <text x="100" y="90" textAnchor="middle" fill={color} fontSize="42" fontWeight="800" fontFamily="var(--font-family)">
            {Math.round(clampedScore)}
          </text>
          <text x="100" y="115" textAnchor="middle" fill="var(--text-secondary)" fontSize="12" fontWeight="500">
            / 100
          </text>
          <text x="100" y="140" textAnchor="middle" fill="var(--text-muted)" fontSize="10" fontWeight="500" textTransform="uppercase" letterSpacing="0.1em">
            {confidence > 0 ? `${(confidence * 100).toFixed(0)}% confidence` : 'Awaiting data'}
          </text>
        </svg>
      </div>

      {/* Breakdown Bars */}
      {breakdownEntries.length > 0 && (
        <div style={breakdownContainerStyle}>
          <div style={{ fontSize: '11px', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '8px', textTransform: 'uppercase', letterSpacing: '0.08em' }}>
            Score Breakdown
          </div>
          {breakdownEntries.map(([key, value]) => (
            <div key={key} style={breakdownRowStyle}>
              <span style={breakdownLabelStyle}>
                {key.replace(/_/g, ' ')}
              </span>
              <div style={barContainerStyle}>
                <div style={{
                  ...barFillStyle,
                  width: `${Math.min(100, value)}%`,
                  background: value > 60 ? 'var(--risk-high)' : value > 30 ? 'var(--risk-medium)' : 'var(--accent-cyan)',
                }} />
              </div>
              <span style={barValueStyle}>{value.toFixed(0)}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

// ── Styles ──
const containerStyle = {
  background: 'var(--bg-card)',
  border: '1px solid var(--border-subtle)',
  borderRadius: 'var(--radius-lg)',
  overflow: 'hidden',
};

const headerStyle = {
  display: 'flex',
  justifyContent: 'space-between',
  alignItems: 'center',
  padding: '12px 16px',
  borderBottom: '1px solid var(--border-subtle)',
};

const gaugeContainerStyle = {
  display: 'flex',
  justifyContent: 'center',
  padding: '24px 16px 16px',
};

const breakdownContainerStyle = {
  padding: '0 16px 16px',
};

const breakdownRowStyle = {
  display: 'flex',
  alignItems: 'center',
  gap: '8px',
  marginBottom: '6px',
};

const breakdownLabelStyle = {
  fontSize: '11px',
  color: 'var(--text-secondary)',
  width: '100px',
  textTransform: 'capitalize',
  flexShrink: 0,
};

const barContainerStyle = {
  flex: 1,
  height: '4px',
  background: 'rgba(255,255,255,0.06)',
  borderRadius: '2px',
  overflow: 'hidden',
};

const barFillStyle = {
  height: '100%',
  borderRadius: '2px',
  transition: 'width 0.4s ease',
};

const barValueStyle = {
  fontSize: '11px',
  color: 'var(--text-muted)',
  width: '28px',
  textAlign: 'right',
  fontFamily: 'var(--font-mono)',
};
