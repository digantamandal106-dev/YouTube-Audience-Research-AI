"""Pydantic schemas and input validation for the YouTube Audience Research backend."""

from __future__ import annotations

from typing import Literal
from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator

AnalysisOption = Literal[
    "audience_problems",
    "faqs",
    "feature_requests",
    "audience_sentiment",
    "content_gaps",
    "video_ideas",
]

ALL_ANALYSIS_OPTIONS: list[AnalysisOption] = [
    "audience_problems",
    "faqs",
    "feature_requests",
    "audience_sentiment",
    "content_gaps",
    "video_ideas",
]

ALLOWED_YOUTUBE_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "music.youtube.com",
    "youtu.be",
    "youtube-nocookie.com",
    "www.youtube-nocookie.com",
}


class AnalyzeRequest(BaseModel):
    """Request payload for analyzing a YouTube video's audience comments."""

    video_url: str = Field(..., min_length=10, max_length=500, description="Full YouTube video URL.")
    max_comments: int = Field(default=100, ge=50, le=500, description="Maximum comments to collect (50-500).")
    options: list[AnalysisOption] = Field(
        default_factory=lambda: list(ALL_ANALYSIS_OPTIONS),
        min_length=1,
        description="Selected analysis modules.",
    )

    @field_validator("video_url")
    @classmethod
    def validate_youtube_url(cls, value: str) -> str:
        """Ensure the provided URL is a valid YouTube HTTP(S) URL."""
        cleaned = value.strip()
        parsed = urlparse(cleaned)
        if parsed.scheme not in {"http", "https"} or parsed.netloc.lower() not in ALLOWED_YOUTUBE_HOSTS:
            raise ValueError("Please enter a valid YouTube URL (e.g. https://www.youtube.com/watch?v=... or https://youtu.be/...).")
        return cleaned


class RepresentativeComment(BaseModel):
    """A real or demo comment supporting an extracted insight."""

    author: str
    comment_text: str
    likes: int = 0
    published_at: str | None = None


class ProblemCluster(BaseModel):
    """Grouped audience problem with frequency count and supporting comments."""

    label: str
    count: int
    percentage: float
    keywords: list[str]
    representative_comments: list[RepresentativeComment]


class FaqItem(BaseModel):
    """Frequently asked question extracted from viewer comments."""

    question: str
    frequency: int
    representative_comments: list[RepresentativeComment]


class SentimentHighlights(BaseModel):
    """Representative comments for each sentiment bucket."""

    positive: list[RepresentativeComment] = Field(default_factory=list)
    neutral: list[RepresentativeComment] = Field(default_factory=list)
    negative: list[RepresentativeComment] = Field(default_factory=list)


class SentimentBreakdown(BaseModel):
    """Audience sentiment distribution across meaningful comments."""

    positive_count: int
    neutral_count: int
    negative_count: int
    positive_pct: float
    neutral_pct: float
    negative_pct: float
    overall_label: str
    highlights: SentimentHighlights


class FeatureRequestItem(BaseModel):
    """Viewer feature or enhancement request extracted from comments."""

    request: str
    count: int
    representative_comments: list[RepresentativeComment]


class ContentGapItem(BaseModel):
    """Topic or follow-up request indicating a content gap."""

    topic: str
    signal_count: int
    description: str
    representative_comments: list[RepresentativeComment]


class VideoIdeaItem(BaseModel):
    """Generated follow-up video idea grounded in audience insights."""

    title: str
    angle: str
    target_audience_need: str
    supporting_comments: list[RepresentativeComment]


class VideoInfo(BaseModel):
    """Metadata for the analyzed YouTube video."""

    video_id: str
    url: str
    title: str
    channel_name: str
    channel_id: str | None = None
    published_at: str | None = None
    duration_formatted: str | None = None
    view_count: int | None = None
    like_count: int | None = None
    comment_count: int | None = None


class ChannelInfo(BaseModel):
    """Metadata for the video's YouTube channel."""

    channel_id: str
    channel_name: str
    custom_url: str | None = None
    subscriber_count: int | None = None
    subscriber_count_hidden: bool = False
    total_views: int | None = None
    video_count: int | None = None


class AnalyzeResponse(BaseModel):
    """Complete structured audience research response."""

    data_source: Literal["live_mcp", "mock_demo"]
    is_mock: bool
    analysis_method: Literal["keyword_baseline", "gemini_llm"]
    analysis_model: str | None = None
    fallback_used: bool = False
    analysis_disclaimer: str
    video: VideoInfo
    channel: ChannelInfo | None = None
    comments_collected: int
    meaningful_comments_analysed: int
    audience_problems: list[ProblemCluster] | None = None
    faqs: list[FaqItem] | None = None
    feature_requests: list[FeatureRequestItem] | None = None
    audience_sentiment: SentimentBreakdown | None = None
    content_gaps: list[ContentGapItem] | None = None
    video_ideas: list[VideoIdeaItem] | None = None
    warnings: list[str] = Field(default_factory=list)


class HealthResponse(BaseModel):
    """Backend and MCP server health status without exposing secrets."""

    status: Literal["ok"]
    mcp_server_path_exists: bool
    mcp_tools_available: list[str]
    youtube_api_configured: bool
    gemini_configured: bool
    gemini_model: str
    analysis_engine: str
