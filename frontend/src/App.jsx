import React, { useEffect, useState } from 'react';
import { AlertCircle, Youtube } from 'lucide-react';
import InputSection from './components/InputSection';
import Dashboard from './components/Dashboard';

const API_BASE_URL = (
  import.meta.env.VITE_API_URL ||
  import.meta.env.VITE_API_BASE_URL ||
  ''
).replace(/\/+$/, '');

const DEFAULT_OPTIONS = [
  'audience_problems',
  'faqs',
  'feature_requests',
  'audience_sentiment',
  'content_gaps',
  'video_ideas',
];

export default function App() {
  const [videoUrl, setVideoUrl] = useState('');
  const [maxComments, setMaxComments] = useState(100);
  const [selectedOptions, setSelectedOptions] = useState(DEFAULT_OPTIONS);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);
  const [health, setHealth] = useState(null);
  const [healthChecked, setHealthChecked] = useState(false);

  useEffect(() => {
    fetch(`${API_BASE_URL}/api/health`)
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        setHealth(data);
        setHealthChecked(true);
      })
      .catch(() => {
        setHealth(null);
        setHealthChecked(true);
      });
  }, []);

  const toggleOption = (optionId) => {
    setSelectedOptions((prev) =>
      prev.includes(optionId)
        ? prev.filter((item) => item !== optionId)
        : [...prev, optionId]
    );
  };

  const handleAnalyze = async () => {
    setError('');
    if (!videoUrl.trim()) {
      setError('Please enter a YouTube video URL.');
      return;
    }
    if (selectedOptions.length === 0) {
      setError('Select at least one analysis option.');
      return;
    }

    setLoading(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          video_url: videoUrl.trim(),
          max_comments: maxComments,
          options: selectedOptions,
        }),
      });
      const rawText = await response.text();
      let payload = null;
      try {
        payload = rawText ? JSON.parse(rawText) : null;
      } catch {
        payload = null;
      }
      if (!response.ok) {
        const msg =
          payload && typeof payload.detail === 'string'
            ? payload.detail
            : payload && Array.isArray(payload.detail)
              ? payload.detail.map((d) => d.msg).join(' ')
              : response.status >= 500
                ? 'Backend server is unreachable on port 8000. Start FastAPI with uvicorn first.'
                : 'Analysis failed.';
        throw new Error(msg);
      }
      setResult(payload);
    } catch (err) {
      setError(err.message || 'Unable to reach backend server.');
    } finally {
      setLoading(false);
    }
  };

  const handleLoadDemo = async () => {
    setError('');
    setLoading(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/demo`, { method: 'POST' });
      const rawText = await response.text();
      let payload = null;
      try {
        payload = rawText ? JSON.parse(rawText) : null;
      } catch {
        payload = null;
      }
      if (!response.ok) {
        throw new Error(
          (payload && payload.detail) ||
            (response.status >= 500
              ? 'Backend server is unreachable on port 8000. Start FastAPI with uvicorn first.'
              : 'Failed to load demo data.')
        );
      }
      setResult(payload);
    } catch (err) {
      setError(err.message || 'Unable to load demo sample.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-icon">
            <Youtube size={22} />
          </div>
          <div>
            <h1>YouTube Audience Research AI</h1>
            <p>
              Connected locally to your YouTube MCP Server (
              {health?.gemini_configured
                ? `Gemini ${health.gemini_model}`
                : 'Keyword Baseline'}
              )
            </p>
          </div>
        </div>

        <div className="health-pill">
          <span
            className={`dot ${
              health?.youtube_api_configured && health?.mcp_tools_available?.length === 3
                ? ''
                : 'warn'
            }`}
          />
          <span>
            {health
              ? `MCP Tools: ${health.mcp_tools_available.length}/3 | YouTube: ${
                  health.youtube_api_configured ? 'Ready' : 'Missing'
                } | AI: ${
                  health.gemini_configured ? health.gemini_model : 'Keyword Fallback'
                }`
              : healthChecked
                ? 'Backend offline (start port 8000)'
                : 'Backend status: Checking...'}
          </span>
        </div>
      </header>

      <InputSection
        videoUrl={videoUrl}
        setVideoUrl={setVideoUrl}
        maxComments={maxComments}
        setMaxComments={setMaxComments}
        selectedOptions={selectedOptions}
        toggleOption={toggleOption}
        onAnalyze={handleAnalyze}
        onLoadDemo={handleLoadDemo}
        loading={loading}
      />

      {error && (
        <div className="banner banner-error" role="alert">
          <AlertCircle size={20} />
          <div>
            <strong>Error</strong>
            <div>{error}</div>
          </div>
        </div>
      )}

      {result && <Dashboard result={result} />}
    </div>
  );
}
