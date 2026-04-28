import React from 'react';

const SEVERITY_COLORS = {
  low: 'var(--severity-low)',
  medium: 'var(--severity-medium)',
  high: 'var(--severity-high)',
  critical: 'var(--severity-critical)',
};

const FLAG_ICONS = {
  gaze_off_screen: '👀',
  suspicious_object: '📱',
  multiple_persons: '👥',
  multiple_speakers: '🎤',
  lip_sync_mismatch: '🔇',
  head_pose_anomaly: '🔄',
  whisper_detected: '🤫',
};

export default function FlagAlerts({ flags = [] }) {
  const sortedFlags = [...flags].sort((a, b) => {
    const order = { critical: 0, high: 1, medium: 2, low: 3 };
    return (order[a.severity] ?? 4) - (order[b.severity] ?? 4);
  });

  return (
    <div style={containerStyle}>
      <div style={headerStyle}>
        <span style={titleStyle}>Active Flags</span>
        {flags.length > 0 && (
          <span style={{
            fontSize: '11px',
            fontWeight: 700,
            padding: '2px 8px',
            borderRadius: '10px',
            background: flags.some(f => f.severity === 'high' || f.severity === 'critical')
              ? 'rgba(239, 68, 68, 0.15)'
              : 'rgba(245, 158, 11, 0.15)',
            color: flags.some(f => f.severity === 'high' || f.severity === 'critical')
              ? 'var(--risk-high)'
              : 'var(--risk-medium)',
          }}>
            {flags.length}
          </span>
        )}
      </div>

      <div style={contentStyle}>
        {sortedFlags.length === 0 ? (
          <div style={emptyStyle}>
            <span style={{ fontSize: '20px' }}>✅</span>
            <span>No flags raised</span>
            <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
              All indicators within normal range
            </span>
          </div>
        ) : (
          sortedFlags.map((flag, i) => {
            const color = SEVERITY_COLORS[flag.severity] || SEVERITY_COLORS.low;
            const icon = FLAG_ICONS[flag.flag_type] || '⚠️';

            return (
              <div
                key={`${flag.flag_type}-${i}`}
                style={{
                  ...flagCardStyle,
                  borderLeftColor: color,
                  animation: `slide-in-right 0.3s ease ${i * 0.05}s both`,
                }}
              >
                <div style={flagHeaderStyle}>
                  <span style={{ fontSize: '16px' }}>{icon}</span>
                  <span style={{
                    flex: 1,
                    fontSize: '13px',
                    fontWeight: 600,
                    color: 'var(--text-primary)',
                  }}>
                    {flag.message}
                  </span>
                  <span style={{
                    fontSize: '10px',
                    fontWeight: 700,
                    padding: '2px 8px',
                    borderRadius: '4px',
                    background: `${color}18`,
                    color: color,
                    textTransform: 'uppercase',
                    letterSpacing: '0.05em',
                    flexShrink: 0,
                  }}>
                    {flag.severity}
                  </span>
                </div>
                {flag.score_contribution > 0 && (
                  <div style={contributionStyle}>
                    Score impact: +{flag.score_contribution.toFixed(1)} pts
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>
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

const titleStyle = {
  fontSize: '12px',
  fontWeight: 600,
  letterSpacing: '0.1em',
  textTransform: 'uppercase',
  color: 'var(--text-secondary)',
};

const contentStyle = {
  padding: '12px',
  display: 'flex',
  flexDirection: 'column',
  gap: '8px',
  maxHeight: '380px',
  overflowY: 'auto',
};

const emptyStyle = {
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  justifyContent: 'center',
  gap: '6px',
  padding: '24px',
  color: 'var(--text-secondary)',
  fontSize: '13px',
};

const flagCardStyle = {
  padding: '12px',
  borderRadius: 'var(--radius-sm)',
  background: 'rgba(255, 255, 255, 0.02)',
  borderLeft: '3px solid',
  transition: 'background var(--transition-fast)',
};

const flagHeaderStyle = {
  display: 'flex',
  alignItems: 'center',
  gap: '10px',
};

const contributionStyle = {
  fontSize: '11px',
  color: 'var(--text-muted)',
  marginTop: '6px',
  paddingLeft: '26px',
  fontFamily: 'var(--font-mono)',
};
