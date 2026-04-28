import React, { useState, useCallback, useEffect } from 'react';
import { useWebSocket } from '../hooks/useWebSocket';
import Header from '../components/Header';
import WebcamFeed from '../components/WebcamFeed';
import RiskMeter from '../components/RiskMeter';
import EventTimeline from '../components/EventTimeline';
import FlagAlerts from '../components/FlagAlerts';
import SessionControls from '../components/SessionControls';

export default function Dashboard() {
  const { isConnected, lastMessage, sessionId, error, startSession, endSession, sendAnalysis } = useWebSocket();

  const [riskScore, setRiskScore] = useState(0);
  const [riskLevel, setRiskLevel] = useState('low');
  const [confidence, setConfidence] = useState(0);
  const [breakdown, setBreakdown] = useState({});
  const [flags, setFlags] = useState([]);
  const [events, setEvents] = useState([]);
  const [details, setDetails] = useState(null);
  const [isActive, setIsActive] = useState(false);

  // Handle incoming analysis results
  useEffect(() => {
    if (!lastMessage) return;

    if (lastMessage.type === 'analysis_result') {
      setRiskScore(lastMessage.risk_score || 0);
      setRiskLevel(lastMessage.risk_level || 'low');
      setConfidence(lastMessage.confidence || 0);
      setBreakdown(lastMessage.breakdown || {});
      setFlags(lastMessage.flags || []);
      setDetails(lastMessage.details || null);

      // Append new events
      if (lastMessage.events?.length > 0) {
        setEvents((prev) => [...prev, ...lastMessage.events]);
      }
    }

    if (lastMessage.type === 'session_started') {
      setIsActive(true);
      setEvents([]);
      setFlags([]);
      setRiskScore(0);
      setBreakdown({});
    }

    if (lastMessage.type === 'session_ended') {
      setIsActive(false);
    }
  }, [lastMessage]);

  const handleStart = useCallback((name) => {
    startSession(name);
  }, [startSession]);

  const handleStop = useCallback(() => {
    endSession();
    setIsActive(false);
  }, [endSession]);

  const handleFrame = useCallback((frameB64, audioB64) => {
    sendAnalysis(frameB64, audioB64);
  }, [sendAnalysis]);

  return (
    <div style={layoutStyle}>
      <Header isConnected={isConnected} sessionId={sessionId} />

      {error && (
        <div style={errorBannerStyle}>
          ⚠️ {error}
        </div>
      )}

      <main style={mainStyle}>
        {/* ── Left Column: Video + Controls ── */}
        <div style={leftColumnStyle}>
          <SessionControls
            isConnected={isConnected}
            sessionId={sessionId}
            onStart={handleStart}
            onStop={handleStop}
          />
          <WebcamFeed isActive={isActive} onFrame={handleFrame} />

          {/* Live Details Panel */}
          {details && (
            <div style={detailsPanelStyle}>
              <div style={detailsHeaderStyle}>Live Analysis Details</div>
              <div style={detailsGridStyle}>
                <DetailItem
                  label="Face Detected"
                  value={details.vision?.face_detected ? '✅ Yes' : '❌ No'}
                />
                <DetailItem
                  label="Persons"
                  value={details.vision?.person_count || 0}
                  alert={details.vision?.person_count > 1}
                />
                <DetailItem
                  label="Gaze Direction"
                  value={details.vision?.gaze?.direction || '—'}
                  alert={details.vision?.gaze?.is_off_screen}
                />
                <DetailItem
                  label="Head Yaw"
                  value={`${details.vision?.head_pose?.yaw?.toFixed(1) || 0}°`}
                />
                <DetailItem
                  label="Speech Active"
                  value={details.audio?.has_speech ? '🟢 Yes' : '⚪ No'}
                />
                <DetailItem
                  label="Speakers"
                  value={details.audio?.speaker_count || 1}
                  alert={details.audio?.speaker_count > 1}
                />
                <DetailItem
                  label="Lip Sync"
                  value={details.lip_sync?.is_synced ? '✅ Synced' : '⚠️ Mismatch'}
                  alert={!details.lip_sync?.is_synced}
                />
                <DetailItem
                  label="Objects"
                  value={details.vision?.objects?.length || 0}
                  alert={details.vision?.objects?.length > 0}
                />
              </div>
              {details.audio?.transcript && (
                <div style={transcriptStyle}>
                  <span style={{ color: 'var(--text-muted)', fontSize: '11px' }}>Transcript:</span>
                  <span style={{ fontSize: '12px' }}>{details.audio.transcript}</span>
                </div>
              )}
            </div>
          )}
        </div>

        {/* ── Right Column: Risk + Flags + Timeline ── */}
        <div style={rightColumnStyle}>
          <RiskMeter
            score={riskScore}
            riskLevel={riskLevel}
            confidence={confidence}
            breakdown={breakdown}
          />
          <FlagAlerts flags={flags} />
          <EventTimeline events={events} />
        </div>
      </main>
    </div>
  );
}

function DetailItem({ label, value, alert }) {
  return (
    <div style={detailItemStyle}>
      <span style={detailLabelStyle}>{label}</span>
      <span style={{
        ...detailValueStyle,
        color: alert ? 'var(--risk-high)' : 'var(--text-primary)',
      }}>
        {value}
      </span>
    </div>
  );
}

// ── Styles ──
const layoutStyle = {
  display: 'flex',
  flexDirection: 'column',
  minHeight: '100vh',
};

const errorBannerStyle = {
  padding: '10px 32px',
  background: 'rgba(239, 68, 68, 0.1)',
  borderBottom: '1px solid rgba(239, 68, 68, 0.2)',
  color: 'var(--risk-high)',
  fontSize: '13px',
  fontWeight: 500,
};

const mainStyle = {
  display: 'grid',
  gridTemplateColumns: '1fr 420px',
  gap: '20px',
  padding: '20px 24px',
  flex: 1,
  maxWidth: '1440px',
  margin: '0 auto',
  width: '100%',
};

const leftColumnStyle = {
  display: 'flex',
  flexDirection: 'column',
  gap: '16px',
};

const rightColumnStyle = {
  display: 'flex',
  flexDirection: 'column',
  gap: '16px',
};

const detailsPanelStyle = {
  background: 'var(--bg-card)',
  border: '1px solid var(--border-subtle)',
  borderRadius: 'var(--radius-lg)',
  overflow: 'hidden',
};

const detailsHeaderStyle = {
  padding: '12px 16px',
  fontSize: '12px',
  fontWeight: 600,
  letterSpacing: '0.1em',
  textTransform: 'uppercase',
  color: 'var(--text-secondary)',
  borderBottom: '1px solid var(--border-subtle)',
};

const detailsGridStyle = {
  display: 'grid',
  gridTemplateColumns: 'repeat(4, 1fr)',
  gap: '1px',
  background: 'var(--border-subtle)',
};

const detailItemStyle = {
  display: 'flex',
  flexDirection: 'column',
  gap: '4px',
  padding: '12px',
  background: 'var(--bg-card)',
};

const detailLabelStyle = {
  fontSize: '10px',
  fontWeight: 600,
  color: 'var(--text-muted)',
  textTransform: 'uppercase',
  letterSpacing: '0.08em',
};

const detailValueStyle = {
  fontSize: '14px',
  fontWeight: 600,
};

const transcriptStyle = {
  padding: '10px 16px',
  borderTop: '1px solid var(--border-subtle)',
  display: 'flex',
  flexDirection: 'column',
  gap: '4px',
};
