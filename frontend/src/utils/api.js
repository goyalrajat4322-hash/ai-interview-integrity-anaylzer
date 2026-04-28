/**
 * API utility — REST endpoints for session management and reports.
 */
const API_BASE = 'http://localhost:8000/api';

export async function fetchSessions() {
  const res = await fetch(`${API_BASE}/sessions`);
  if (!res.ok) throw new Error('Failed to fetch sessions');
  return res.json();
}

export async function fetchSession(sessionId) {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}`);
  if (!res.ok) throw new Error('Session not found');
  return res.json();
}

export async function createSession(candidateName) {
  const res = await fetch(`${API_BASE}/sessions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ candidate_name: candidateName }),
  });
  if (!res.ok) throw new Error('Failed to create session');
  return res.json();
}

export async function fetchJsonReport(sessionId) {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/report/json`);
  if (!res.ok) throw new Error('Report not found');
  return res.json();
}

export function getPdfReportUrl(sessionId) {
  return `${API_BASE}/sessions/${sessionId}/report/pdf`;
}

export async function healthCheck() {
  try {
    const res = await fetch(`${API_BASE}/health`);
    return res.ok;
  } catch {
    return false;
  }
}
