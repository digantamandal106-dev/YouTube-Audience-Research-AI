"""Explicit Mock Demo dataset for previewing the dashboard without calling YouTube."""

from __future__ import annotations

from backend.analyzer import KeywordBaselineAnalyzer
from backend.schemas import AnalyzeResponse, ChannelInfo, VideoInfo

DEMO_VIDEO = VideoInfo(
    video_id="DEMO_VIDEO_ID",
    url="https://www.youtube.com/watch?v=DEMO_VIDEO_ID",
    title="[DEMO SAMPLE] Building Local AI Agents with Python & MCP",
    channel_name="Demo Creator Lab",
    channel_id="UC_DEMO_CHANNEL_ID",
    published_at="2026-10-15T14:30:00Z",
    duration_formatted="18:42",
    view_count=48250,
    like_count=2410,
    comment_count=184,
)

DEMO_CHANNEL = ChannelInfo(
    channel_id="UC_DEMO_CHANNEL_ID",
    channel_name="Demo Creator Lab",
    custom_url="@democreatorlab",
    subscriber_count=125000,
    subscriber_count_hidden=False,
    total_views=3450000,
    video_count=96,
)

DEMO_COMMENTS = [
    {
        "author": "@alex_dev",
        "comment_text": "Great tutorial! However I got an import error on Windows when setting up the .env file. Any fix?",
        "likes": 42,
        "published_at": "2026-10-16T09:12:00Z",
    },
    {
        "author": "@priya_codes",
        "comment_text": "How do I connect this to a React frontend without exposing my API key?",
        "likes": 31,
        "published_at": "2026-10-16T11:45:00Z",
    },
    {
        "author": "@marcus_k",
        "comment_text": "Please make a part 2 showing a real-world project with error handling and rate limits!",
        "likes": 27,
        "published_at": "2026-10-17T08:05:00Z",
    },
    {
        "author": "@sara_ui",
        "comment_text": "The code font was a little too small to see on mobile, could you zoom in next video?",
        "likes": 19,
        "published_at": "2026-10-17T15:20:00Z",
    },
    {
        "author": "@dev_nina",
        "comment_text": "Awesome explanation, super clean and easy to follow. Saved me hours of setup!",
        "likes": 15,
        "published_at": "2026-10-18T10:00:00Z",
    },
    {
        "author": "@jordan_py",
        "comment_text": "My pip install failed on Python 3.15 because of a missing dependency version. What version do you recommend?",
        "likes": 12,
        "published_at": "2026-10-18T18:30:00Z",
    },
    {
        "author": "@sam_tech",
        "comment_text": "Confused at 10:25 — why did you skip the virtual environment activation step?",
        "likes": 9,
        "published_at": "2026-10-19T07:50:00Z",
    },
    {
        "author": "@linda_w",
        "comment_text": "Does this work with Gemini API as well, or only local rules?",
        "likes": 8,
        "published_at": "2026-10-19T14:15:00Z",
    },
]


def build_demo_response() -> AnalyzeResponse:
    """Return a clearly labeled mock demo response using the same Local Analyzer."""
    analyzer = KeywordBaselineAnalyzer()
    analysis = analyzer.analyze(
        video_title=DEMO_VIDEO.title,
        comments=DEMO_COMMENTS,
        options=[
            "audience_problems",
            "faqs",
            "feature_requests",
            "audience_sentiment",
            "content_gaps",
            "video_ideas",
        ],
    )

    return AnalyzeResponse(
        data_source="mock_demo",
        is_mock=True,
        analysis_method=analysis["analysis_method"],
        analysis_model=None,
        fallback_used=False,
        analysis_disclaimer=(
            "MOCK DEMO DATA: These video details and comments are synthetic sample data, "
            "not real YouTube research. " + analysis["analysis_disclaimer"]
        ),
        video=DEMO_VIDEO,
        channel=DEMO_CHANNEL,
        comments_collected=analysis["comments_collected"],
        meaningful_comments_analysed=analysis["meaningful_comments_analysed"],
        audience_problems=analysis["audience_problems"],
        faqs=analysis["faqs"],
        feature_requests=analysis.get("feature_requests"),
        audience_sentiment=analysis["audience_sentiment"],
        content_gaps=analysis["content_gaps"],
        video_ideas=analysis["video_ideas"],
        warnings=["Demo mode active — no YouTube API quota was used."],
    )
