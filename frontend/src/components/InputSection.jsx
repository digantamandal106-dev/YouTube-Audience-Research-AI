import React from 'react';
import { Loader2, Play, Sparkles } from 'lucide-react';

const ANALYSIS_OPTIONS = [
  { id: 'audience_problems', label: 'Audience problems' },
  { id: 'faqs', label: 'Frequently asked questions' },
  { id: 'feature_requests', label: 'Feature requests' },
  { id: 'audience_sentiment', label: 'Audience sentiment' },
  { id: 'content_gaps', label: 'Content gaps' },
  { id: 'video_ideas', label: 'Video ideas' },
];

const COMMENT_LIMITS = [50, 100, 200, 300, 500];

export default function InputSection({
  videoUrl,
  setVideoUrl,
  maxComments,
  setMaxComments,
  selectedOptions,
  toggleOption,
  onAnalyze,
  onLoadDemo,
  loading,
}) {
  const handleSubmit = (e) => {
    e.preventDefault();
    onAnalyze();
  };

  return (
    <form className="card input-card" onSubmit={handleSubmit}>
      <div className="form-grid">
        <div className="field">
          <label htmlFor="youtube-url">YouTube Video URL</label>
          <input
            id="youtube-url"
            type="url"
            placeholder="https://www.youtube.com/watch?v=..."
            value={videoUrl}
            onChange={(e) => setVideoUrl(e.target.value)}
            required
          />
        </div>

        <div className="field">
          <label htmlFor="comment-limit">Comment Limit (50–500)</label>
          <select
            id="comment-limit"
            value={maxComments}
            onChange={(e) => setMaxComments(Number(e.target.value))}
          >
            {COMMENT_LIMITS.map((limit) => (
              <option key={limit} value={limit}>
                Up to {limit} comments
              </option>
            ))}
          </select>
        </div>
      </div>

      <div style={{ marginTop: 16 }}>
        <span style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--muted)' }}>
          Analysis Options
        </span>
        <div className="options-row">
          {ANALYSIS_OPTIONS.map((opt) => {
            const active = selectedOptions.includes(opt.id);
            return (
              <label
                key={opt.id}
                className={`option-chip ${active ? 'active' : ''}`}
              >
                <input
                  type="checkbox"
                  checked={active}
                  onChange={() => toggleOption(opt.id)}
                />
                <span>{opt.label}</span>
              </label>
            );
          })}
        </div>
      </div>

      <div className="actions-row">
        <button
          type="submit"
          className="btn btn-primary"
          disabled={loading || selectedOptions.length === 0}
        >
          {loading ? <Loader2 size={17} className="spin" /> : <Play size={17} />}
          <span>{loading ? 'Analyzing via MCP Server...' : 'Analyze Video'}</span>
        </button>

        <button
          type="button"
          className="btn btn-secondary"
          onClick={onLoadDemo}
          disabled={loading}
        >
          <Sparkles size={17} />
          <span>Load Mock Demo Sample</span>
        </button>
      </div>
    </form>
  );
}
