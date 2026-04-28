import React, { useEffect, useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { ArrowLeft, Download, Shield, ShieldAlert, History, Video } from 'lucide-react';

const SessionHistory = () => {
  const [sessions, setSessions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const navigate = useNavigate();

  useEffect(() => {
    const fetchSessions = async () => {
      const token = localStorage.getItem('token');
      if (!token) {
        navigate('/login');
        return;
      }

      try {
        const response = await fetch('http://localhost:8000/api/sessions', {
          headers: {
            'Authorization': `Bearer ${token}`
          }
        });

        if (response.ok) {
          const data = await response.json();
          setSessions(data);
        } else if (response.status === 401) {
          localStorage.removeItem('token');
          navigate('/login');
        } else {
          setError('Failed to fetch sessions');
        }
      } catch (err) {
        setError('Network error');
      } finally {
        setLoading(false);
      }
    };

    fetchSessions();
  }, [navigate]);

  const handleDownload = async (sessionId) => {
    const token = localStorage.getItem('token');
    try {
      const response = await fetch(`http://localhost:8000/api/download_report/${sessionId}`, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      
      if (response.ok) {
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `report_${sessionId}.pdf`;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);
      } else {
        alert('Failed to download report');
      }
    } catch (err) {
      alert('Error downloading report');
    }
  };

  const handleVideoDownload = async (sessionId) => {
    const token = localStorage.getItem('token');
    try {
      const response = await fetch(`http://localhost:8000/api/download_video/${sessionId}`, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      
      if (response.ok) {
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `session_video_${sessionId}.mp4`;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);
      } else {
        alert('Failed to download video. It may not exist for this session.');
      }
    } catch (err) {
      alert('Error downloading video');
    }
  };

  const getRiskStatus = (score) => {
    if (score < 20) return { label: 'Clean', color: 'text-green-400', icon: <Shield size={16} /> };
    if (score < 45) return { label: 'Low Risk', color: 'text-yellow-400', icon: <Shield size={16} /> };
    return { label: 'Suspicious', color: 'text-red-400', icon: <ShieldAlert size={16} /> };
  };

  return (
    <div className="min-h-screen bg-[#0a0a0f] p-8">
      <div className="max-w-6xl mx-auto">
        <div className="flex items-center justify-between mb-8">
          <div className="flex items-center gap-4">
            <Link to="/" className="p-2 bg-white/5 rounded-lg text-white/70 hover:bg-white/10 hover:text-white transition-colors">
              <ArrowLeft size={20} />
            </Link>
            <div>
              <h1 className="text-2xl font-bold text-white flex items-center gap-2">
                <History className="text-blue-400" />
                Session History
              </h1>
              <p className="text-white/50 text-sm">View past interview analyses and download reports</p>
            </div>
          </div>
        </div>

        {error && (
          <div className="mb-6 p-4 rounded-lg bg-red-500/10 border border-red-500/20 text-red-400">
            {error}
          </div>
        )}

        <div className="bg-[#111116] border border-white/5 rounded-xl overflow-hidden shadow-2xl">
          {loading ? (
            <div className="p-12 text-center text-white/50">Loading sessions...</div>
          ) : sessions.length === 0 ? (
            <div className="p-12 text-center text-white/50">No sessions found. Start an interview analysis to see it here.</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="bg-white/5 border-b border-white/10 text-white/70 text-sm">
                    <th className="p-4 font-medium">Session ID</th>
                    <th className="p-4 font-medium">Candidate</th>
                    <th className="p-4 font-medium">Date</th>
                    <th className="p-4 font-medium">Risk Score</th>
                    <th className="p-4 font-medium">Status</th>
                    <th className="p-4 font-medium text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/5">
                  {sessions.map((session) => {
                    const status = getRiskStatus(session.final_risk_score);
                    return (
                      <tr key={session.id} className="hover:bg-white/[0.02] transition-colors group">
                        <td className="p-4 text-white/70 font-mono text-sm">{session.id}</td>
                        <td className="p-4 text-white">{session.candidate_name || 'Unknown'}</td>
                        <td className="p-4 text-white/70 text-sm">
                          {new Date(session.start_time).toLocaleString()}
                        </td>
                        <td className="p-4">
                          <div className="flex items-center gap-2">
                            <div className="w-16 h-1.5 bg-black/50 rounded-full overflow-hidden">
                              <div 
                                className={`h-full ${status.color.replace('text-', 'bg-')}`} 
                                style={{ width: `${Math.min(session.final_risk_score, 100)}%` }}
                              />
                            </div>
                            <span className="text-white text-sm font-medium">{session.final_risk_score.toFixed(1)}</span>
                          </div>
                        </td>
                        <td className="p-4">
                          <div className={`flex items-center gap-1.5 text-sm font-medium ${status.color}`}>
                            {status.icon}
                            {status.label}
                          </div>
                        </td>
                        <td className="p-4 text-right">
                          {session.status === 'completed' ? (
                            <div className="flex items-center justify-end gap-2 opacity-0 group-hover:opacity-100 focus-within:opacity-100">
                              <button
                                onClick={() => handleDownload(session.id)}
                                className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-blue-500/10 hover:bg-blue-500/20 text-blue-400 rounded-lg text-sm font-medium transition-colors border border-blue-500/20"
                                title="Download PDF Report"
                              >
                                <Download size={16} />
                                PDF
                              </button>
                              <button
                                onClick={() => handleVideoDownload(session.id)}
                                className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-purple-500/10 hover:bg-purple-500/20 text-purple-400 rounded-lg text-sm font-medium transition-colors border border-purple-500/20"
                                title="Download Session Video"
                              >
                                <Video size={16} />
                                Video
                              </button>
                            </div>
                          ) : (
                            <span className="text-white/40 text-sm italic">In progress...</span>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default SessionHistory;
