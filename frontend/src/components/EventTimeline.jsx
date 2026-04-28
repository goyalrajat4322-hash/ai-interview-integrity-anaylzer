import React, { useRef, useEffect } from 'react';

const SEVERITY_COLORS = {
  low: 'var(--severity-low)',
  medium: 'var(--severity-medium)',
  high: 'var(--severity-high)',
  critical: 'var(--severity-critical)',
};

const SEVERITY_ICONS = {
  object_detected: '📱',
  sustained_off_screen_gaze: '👀',
  sustained_head_turn: '🔄',
  multiple_persons: '👥',
  multiple_speakers: '🎤',
  whisper_detected: '🤫',
  lip_sync_mismatch: '🔇',
};

export default function EventTimeline({ events = [] }) {
  const scrollRef = useRef(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [events.length]);

  return (
    <div style={containerStyle}>
      <div style={headerStyle}>
        <span style={titleStyle}>Event Timeline</span>
        <span style={countStyle}>{events.length} events</span>
      </div>

      <div ref={scrollRef} style={scrollAreaStyle}>
        {events.length === 0 ? (
          <div style={emptyStyle}>
            <span style={{ fontSize: '24px', opacity: 0.5 }}>📋</span>
            <span>No events recorded yet</span>
            <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
              Events will appear here during analysis
            </span>
          </div>
        ) : (
          <div style={timelineStyle}>
            {events.map((event, i) => {
              const color = SEVERITY_COLORS[event.severity] || SEVERITY_COLORS.low;
              const icon = SEVERITY_ICONS[event.event_type] || '⚠️';
              return (
                <div key={i} style={eventItemStyle} className="animate-fade-in">
                  {/* Timeline line */}
                  <div style={lineContainerStyle}>
                    <div style={{ ...dotStyle, background: color, boxShadow: `0 0 8px ${color}40` }} />
                    {i < events.length - 1 && <div style={lineStyle} />}
                  </div>
                  {/* Content */}
                  <div style={contentStyle}>
                    <div style={eventHeaderStyle}>
                      <span style={{ fontSize: '14px' }}>{icon}</span>
                      <span style={{
                        fontSize: '10px',
                        fontFamily: 'var(--font-mono)',
                        color: 'var(--text-muted)',
                        background: 'rgba(255,255,255,0.04)',
                        padding: '1px 6px',
                        borderRadius: '4px',
                      }}>
                        {formatTime(event.time)}
                      </span>
                      <span style={{
                        fontSize: '10px',
                        fontWeight: 600,
                        padding: '1px 6px',
                        borderRadius: '4px',
                        background: `${color}15`,
                        color: color,
                        textTransform: 'uppercase',
                      }}>
                        {event.severity}
                      </span>
                    </div>
                    <div style={descriptionStyle}>
                      {event.description}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}

function formatTime(seconds) {
  if (typeof seconds !== 'number') return '--:--';
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
}

// ── Styles ──
const containerStyle = {
  background: 'var(--bg-card)',
  border: '1px solid var(--border-subtle)',
  borderRadius: 'var(--radius-lg)',
  overflow: 'hidden',
  display: 'flex',
  flexDirection: 'column',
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

const countStyle = {
  fontSize: '11px',
  color: 'var(--text-muted)',
  fontFamily: 'var(--font-mono)',
};

const scrollAreaStyle = {
  flex: 1,
  overflowY: 'auto',
  padding: '12px 16px',
  maxHeight: '380px',
};

const emptyStyle = {
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  justifyContent: 'center',
  gap: '6px',
  padding: '32px 16px',
  color: 'var(--text-secondary)',
  fontSize: '13px',
  textAlign: 'center',
};

const timelineStyle = {
  display: 'flex',
  flexDirection: 'column',
};

const eventItemStyle = {
  display: 'flex',
  gap: '12px',
  minHeight: '48px',
};

const lineContainerStyle = {
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  width: '12px',
  flexShrink: 0,
};

const dotStyle = {
  width: '10px',
  height: '10px',
  borderRadius: '50%',
  flexShrink: 0,
  marginTop: '4px',
};

const lineStyle = {
  width: '2px',
  flex: 1,
  background: 'rgba(255,255,255,0.06)',
  marginTop: '4px',
};

const contentStyle = {
  flex: 1,
  paddingBottom: '12px',
};

const eventHeaderStyle = {
  display: 'flex',
  alignItems: 'center',
  gap: '6px',
  marginBottom: '4px',
};

const descriptionStyle = {
  fontSize: '13px',
  color: 'var(--text-primary)',
  lineHeight: 1.4,
};
