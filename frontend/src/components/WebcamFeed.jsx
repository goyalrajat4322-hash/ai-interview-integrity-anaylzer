import React, { useRef, useEffect, useCallback, useState } from 'react';

const FRAME_RATE = 5; // 5 FPS for analysis
const AUDIO_BUFFER_SIZE = 4096;

export default function WebcamFeed({ isActive, onFrame }) {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const streamRef = useRef(null);
  const audioContextRef = useRef(null);
  const processorRef = useRef(null);
  const audioBufferRef = useRef([]);
  const intervalRef = useRef(null);
  const [hasPermission, setHasPermission] = useState(null);
  const [isMirrored, setIsMirrored] = useState(true);

  // Start webcam + mic
  const startMedia = useCallback(async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: 640, height: 480, facingMode: 'user' },
        audio: { sampleRate: 16000, channelCount: 1, echoCancellation: true },
      });

      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
      }
      setHasPermission(true);

      // Setup audio capture
      const audioCtx = new (window.AudioContext || window.webkitAudioContext)({
        sampleRate: 16000,
      });
      audioContextRef.current = audioCtx;
      const source = audioCtx.createMediaStreamSource(stream);
      const processor = audioCtx.createScriptProcessor(AUDIO_BUFFER_SIZE, 1, 1);
      processorRef.current = processor;

      processor.onaudioprocess = (e) => {
        const samples = e.inputBuffer.getChannelData(0);
        audioBufferRef.current.push(new Float32Array(samples));
        // Keep max 3 seconds of audio buffer
        while (audioBufferRef.current.length > 12) {
          audioBufferRef.current.shift();
        }
      };

      source.connect(processor);
      processor.connect(audioCtx.destination);
    } catch (err) {
      console.error('Media access error:', err);
      setHasPermission(false);
    }
  }, []);

  // Stop webcam + mic
  const stopMedia = useCallback(() => {
    if (intervalRef.current) clearInterval(intervalRef.current);
    if (processorRef.current) processorRef.current.disconnect();
    if (audioContextRef.current) audioContextRef.current.close();
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
    }
    audioBufferRef.current = [];
  }, []);

  // Capture frame + audio and send to parent
  const captureAndSend = useCallback(() => {
    if (!videoRef.current || !canvasRef.current || !onFrame) return;

    const video = videoRef.current;
    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');

    canvas.width = 640;
    canvas.height = 480;
    ctx.drawImage(video, 0, 0, 640, 480);

    // Get frame as base64 JPEG (strip data URL prefix)
    const frameDataUrl = canvas.toDataURL('image/jpeg', 0.7);
    const frameBase64 = frameDataUrl.split(',')[1];

    // Get audio buffer
    let audioBase64 = '';
    if (audioBufferRef.current.length > 0) {
      const combined = new Float32Array(
        audioBufferRef.current.reduce((acc, buf) => acc + buf.length, 0)
      );
      let offset = 0;
      for (const buf of audioBufferRef.current) {
        combined.set(buf, offset);
        offset += buf.length;
      }
      audioBase64 = arrayBufferToBase64(combined.buffer);
      audioBufferRef.current = [];
    }

    onFrame(frameBase64, audioBase64);
  }, [onFrame]);

  // Start/stop capture based on isActive
  useEffect(() => {
    if (isActive) {
      startMedia();
    } else {
      stopMedia();
    }
    return () => stopMedia();
  }, [isActive, startMedia, stopMedia]);

  // Frame capture interval
  useEffect(() => {
    if (isActive && hasPermission) {
      intervalRef.current = setInterval(captureAndSend, 1000 / FRAME_RATE);
    } else {
      if (intervalRef.current) clearInterval(intervalRef.current);
    }
    return () => {
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, [isActive, hasPermission, captureAndSend]);

  return (
    <div style={containerStyle}>
      <div style={labelStyle}>
        <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          <span style={{
            width: '8px', height: '8px', borderRadius: '50%',
            background: isActive ? '#EF4444' : 'var(--text-muted)',
            animation: isActive ? 'pulse-glow 1.5s infinite' : 'none',
            boxShadow: isActive ? '0 0 8px rgba(239, 68, 68, 0.6)' : 'none',
          }} />
          {isActive ? 'LIVE' : 'STANDBY'}
        </span>
        <button
          onClick={() => setIsMirrored((m) => !m)}
          style={mirrorBtnStyle}
          title="Toggle mirror"
        >
          ⇔
        </button>
      </div>

      <div style={videoContainerStyle}>
        {hasPermission === false && (
          <div style={permissionErrorStyle}>
            <span style={{ fontSize: '32px', marginBottom: '8px' }}>📷</span>
            <span>Camera/Mic access required</span>
            <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
              Please allow access in your browser settings
            </span>
          </div>
        )}

        <video
          ref={videoRef}
          autoPlay
          playsInline
          muted
          style={{
            ...videoStyle,
            transform: isMirrored ? 'scaleX(-1)' : 'none',
            display: hasPermission === false ? 'none' : 'block',
          }}
        />

        {!isActive && hasPermission !== false && (
          <div style={overlayStyle}>
            <span style={{ fontSize: '40px' }}>🎥</span>
            <span style={{ fontWeight: 600 }}>Ready to Analyze</span>
            <span style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>
              Start a session to begin real-time analysis
            </span>
          </div>
        )}
      </div>

      <canvas ref={canvasRef} style={{ display: 'none' }} />
    </div>
  );
}

function arrayBufferToBase64(buffer) {
  const bytes = new Uint8Array(buffer);
  let binary = '';
  for (let i = 0; i < bytes.byteLength; i++) {
    binary += String.fromCharCode(bytes[i]);
  }
  return btoa(binary);
}

// ── Styles ──
const containerStyle = {
  borderRadius: 'var(--radius-lg)',
  overflow: 'hidden',
  background: 'var(--bg-card)',
  border: '1px solid var(--border-subtle)',
};

const labelStyle = {
  display: 'flex',
  justifyContent: 'space-between',
  alignItems: 'center',
  padding: '10px 16px',
  fontSize: '12px',
  fontWeight: 600,
  letterSpacing: '0.1em',
  textTransform: 'uppercase',
  color: 'var(--text-secondary)',
  borderBottom: '1px solid var(--border-subtle)',
};

const mirrorBtnStyle = {
  background: 'rgba(255,255,255,0.05)',
  border: '1px solid var(--border-subtle)',
  color: 'var(--text-secondary)',
  borderRadius: '6px',
  padding: '2px 8px',
  cursor: 'pointer',
  fontSize: '14px',
};

const videoContainerStyle = {
  position: 'relative',
  width: '100%',
  aspectRatio: '4 / 3',
  background: '#000',
};

const videoStyle = {
  width: '100%',
  height: '100%',
  objectFit: 'cover',
};

const overlayStyle = {
  position: 'absolute',
  inset: 0,
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  justifyContent: 'center',
  gap: '8px',
  background: 'rgba(0, 0, 0, 0.7)',
  color: 'var(--text-primary)',
};

const permissionErrorStyle = {
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  justifyContent: 'center',
  gap: '8px',
  padding: '40px',
  color: 'var(--risk-high)',
  textAlign: 'center',
};
