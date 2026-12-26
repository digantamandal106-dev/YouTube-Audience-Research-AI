import React from 'react';
import {
  AlertTriangle,
  BarChart3,
  CheckCircle2,
  Compass,
  HelpCircle,
  Lightbulb,
  MessageSquare,
  SmilePlus,
  Wrench,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

function CommentQuotes({ comments }) {
  if (!comments || comments.length === 0) return null;
  return (
    <div>
      {comments.map((c, idx) => (
        <div key={idx} className="comment-quote">
          <div>"{c.comment_text}"</div>
          <div className="comment-meta">
            <span>{c.author}</span>
            <span>{c.likes} likes</span>
          </div>
        </div>
      ))}
    </div>
  );
}

export default function Dashboard({ result }) {
  const {
    is_mock,
    analysis_method,
    analysis_model,
    fallback_used,
    analysis_disclaimer,
    video,
    channel,
    comments_collected,
    meaningful_comments_analysed,
    audience_problems,
    faqs,
    feature_requests,
    audience_sentiment,
    content_gaps,
    video_ideas,
    warnings,
  } = result;

  const bannerClass = is_mock
    ? 'banner-mock'
    : analysis_method === 'gemini_llm'
      ? 'banner-live'
      : 'banner-mock';

  const bannerTitle = is_mock
    ? 'MOCK DEMO DATA — Not Real YouTube Research'
    : analysis_method === 'gemini_llm'
      ? `LIVE YOUTUBE MCP + GEMINI AI (${analysis_model || 'gemini-3.5-flash-lite'})`
      : fallback_used
        ? 'LIVE YOUTUBE MCP + KEYWORD FALLBACK (Gemini Unavailable)'
        : 'LIVE YOUTUBE MCP + KEYWORD BASELINE';

  return (
    <div>
      {/* Explicit Data Source Banner */}
      <div className={`banner ${bannerClass}`}>
        {is_mock || analysis_method !== 'gemini_llm' ? (
          <AlertTriangle size={20} />
        ) : (
          <CheckCircle2 size={20} />
        )}
        <div>
          <strong>{bannerTitle}</strong>
          <div style={{ marginTop: 4 }}>{analysis_disclaimer}</div>
          {warnings && warnings.length > 0 && (
            <div style={{ marginTop: 6, fontSize: '0.84rem', opacity: 0.9 }}>
              Notes: {warnings.join(' | ')}
            </div>
          )}
        </div>
      </div>

      {/* Video + Channel + Comment Counts */}
      <div className="summary-grid">
        <div className="card">
          <div className="stat-label">Video &amp; Channel</div>
          <h2 style={{ margin: '6px 0', fontSize: '1.18rem' }}>{video.title}</h2>
          <div style={{ color: 'var(--muted)', fontSize: '0.92rem' }}>
            Channel: <strong style={{ color: 'var(--text)' }}>{channel?.channel_name || video.channel_name}</strong>
            {channel?.custom_url ? ` (${channel.custom_url})` : ''}
          </div>
          <div className="meta-pills">
            {video.duration_formatted && (
              <span className="meta-pill">Duration: {video.duration_formatted}</span>
            )}
            {video.view_count != null && (
              <span className="meta-pill">{video.view_count.toLocaleString()} views</span>
            )}
            {video.like_count != null && (
              <span className="meta-pill">{video.like_count.toLocaleString()} likes</span>
            )}
            {channel?.subscriber_count != null && (
              <span className="meta-pill">
                {channel.subscriber_count.toLocaleString()} subscribers
              </span>
            )}
          </div>
        </div>

        <div className="card">
          <div className="stat-label">Comments Collected</div>
          <div className="stat-value">{comments_collected}</div>
          <div style={{ color: 'var(--muted)', fontSize: '0.84rem' }}>
            Public top-level comments fetched
          </div>
        </div>

        <div className="card">
          <div className="stat-label">Meaningful Comments Analysed</div>
          <div className="stat-value">{meaningful_comments_analysed}</div>
          <div style={{ color: 'var(--muted)', fontSize: '0.84rem' }}>
            Filtered out spam, duplicates &amp; short noise
          </div>
        </div>
      </div>

      {/* Insights Grid */}
      <div className="dashboard-grid">
        {/* 4. Audience Problems with Frequency Chart */}
        {audience_problems && (
          <div className="card full-span">
            <h3 className="section-title">
              <BarChart3 size={19} /> Audience Problems &amp; Frequency
            </h3>
            {audience_problems.length === 0 ? (
              <p style={{ color: 'var(--muted)' }}>
                No recurring problem keywords detected in the analysed comments.
              </p>
            ) : (
              <>
                <div style={{ width: '100%', height: 240, marginBottom: 16 }}>
                  <ResponsiveContainer>
                    <BarChart
                      data={audience_problems}
                      margin={{ top: 10, right: 20, left: 0, bottom: 10 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#263354" />
                      <XAxis dataKey="label" stroke="#9aa8c7" tick={{ fontSize: 12 }} />
                      <YAxis stroke="#9aa8c7" allowDecimals={false} />
                      <Tooltip
                        contentStyle={{
                          background: '#12192e',
                          border: '1px solid #263354',
                          borderRadius: 8,
                        }}
                      />
                      <Bar dataKey="count" fill="#6366f1" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>

                {audience_problems.map((prob, idx) => (
                  <div key={idx} className="insight-item">
                    <div className="insight-head">
                      <strong>{prob.label}</strong>
                      <span className="badge">
                        {prob.count} mentions ({prob.percentage}%)
                      </span>
                    </div>
                    <div style={{ fontSize: '0.82rem', color: 'var(--muted)' }}>
                      Matched keywords: {prob.keywords.join(', ')}
                    </div>
                    <CommentQuotes comments={prob.representative_comments} />
                  </div>
                ))}
              </>
            )}
          </div>
        )}

        {/* 6. Audience Sentiment */}
        {audience_sentiment && (
          <div className="card">
            <h3 className="section-title">
              <SmilePlus size={19} /> Audience Sentiment — {audience_sentiment.overall_label}
            </h3>
            <div className="sentiment-bars">
              <div className="sentiment-box">
                <div style={{ color: '#34d399', fontWeight: 700, fontSize: '1.35rem' }}>
                  {audience_sentiment.positive_pct}%
                </div>
                <div className="stat-label">
                  Positive ({audience_sentiment.positive_count})
                </div>
              </div>
              <div className="sentiment-box">
                <div style={{ color: '#9aa8c7', fontWeight: 700, fontSize: '1.35rem' }}>
                  {audience_sentiment.neutral_pct}%
                </div>
                <div className="stat-label">
                  Neutral ({audience_sentiment.neutral_count})
                </div>
              </div>
              <div className="sentiment-box">
                <div style={{ color: '#f87171', fontWeight: 700, fontSize: '1.35rem' }}>
                  {audience_sentiment.negative_pct}%
                </div>
                <div className="stat-label">
                  Negative ({audience_sentiment.negative_count})
                </div>
              </div>
            </div>

            {audience_sentiment.highlights?.positive?.length > 0 && (
              <div className="insight-item">
                <strong>Positive Highlights</strong>
                <CommentQuotes comments={audience_sentiment.highlights.positive} />
              </div>
            )}
            {audience_sentiment.highlights?.negative?.length > 0 && (
              <div className="insight-item">
                <strong>Critical / Negative Highlights</strong>
                <CommentQuotes comments={audience_sentiment.highlights.negative} />
              </div>
            )}
          </div>
        )}

        {/* 5. Frequently Asked Questions */}
        {faqs && (
          <div className="card">
            <h3 className="section-title">
              <HelpCircle size={19} /> Frequently Asked Questions
            </h3>
            {faqs.length === 0 ? (
              <p style={{ color: 'var(--muted)' }}>
                No explicit viewer questions detected in the analysed comments.
              </p>
            ) : (
              faqs.map((faq, idx) => (
                <div key={idx} className="insight-item">
                  <div className="insight-head">
                    <strong>{faq.question}</strong>
                    <span className="badge">{faq.frequency}x</span>
                  </div>
                  <CommentQuotes comments={faq.representative_comments} />
                </div>
              ))
            )}
          </div>
        )}

        {/* 5b. Feature Requests */}
        {feature_requests && (
          <div className="card">
            <h3 className="section-title">
              <Wrench size={19} /> Feature Requests
            </h3>
            {feature_requests.length === 0 ? (
              <p style={{ color: 'var(--muted)' }}>
                No explicit feature or enhancement requests detected in the analysed comments.
              </p>
            ) : (
              feature_requests.map((feat, idx) => (
                <div key={idx} className="insight-item">
                  <div className="insight-head">
                    <strong>{feat.request}</strong>
                    <span className="badge">{feat.count} mentions</span>
                  </div>
                  <CommentQuotes comments={feat.representative_comments} />
                </div>
              ))
            )}
          </div>
        )}

        {/* 7. Content Gaps */}
        {content_gaps && (
          <div className="card">
            <h3 className="section-title">
              <Compass size={19} /> Content Gaps
            </h3>
            {content_gaps.length === 0 ? (
              <p style={{ color: 'var(--muted)' }}>
                No explicit follow-up or missing-topic requests detected.
              </p>
            ) : (
              content_gaps.map((gap, idx) => (
                <div key={idx} className="insight-item">
                  <div className="insight-head">
                    <strong>{gap.topic}</strong>
                    <span className="badge">{gap.signal_count} signals</span>
                  </div>
                  <div style={{ fontSize: '0.88rem', color: 'var(--muted)' }}>
                    {gap.description}
                  </div>
                  <CommentQuotes comments={gap.representative_comments} />
                </div>
              ))
            )}
          </div>
        )}

        {/* 8. Video Ideas */}
        {video_ideas && (
          <div className="card">
            <h3 className="section-title">
              <Lightbulb size={19} /> Generated Video Ideas
            </h3>
            {video_ideas.map((idea, idx) => (
              <div key={idx} className="insight-item">
                <div className="insight-head">
                  <strong>{idea.title}</strong>
                  <span className="badge">Idea #{idx + 1}</span>
                </div>
                <div style={{ fontSize: '0.88rem', marginBottom: 4 }}>{idea.angle}</div>
                <div style={{ fontSize: '0.82rem', color: 'var(--muted)' }}>
                  <MessageSquare size={13} style={{ verticalAlign: 'middle', marginRight: 5 }} />
                  {idea.target_audience_need}
                </div>
                <CommentQuotes comments={idea.supporting_comments} />
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
