"""FastAPI backend for YouTube Audience Research AI connected to the local MCP server."""

from __future__ import annotations

import gc
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.mcp_client import MCPDataError, YouTubeMCPClient, is_youtube_api_configured
from backend.schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    ChannelInfo,
    HealthResponse,
    VideoInfo,
)

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=ENV_PATH, override=False)

DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
HEALTH_CACHE_TTL_SECONDS = 300
_cached_tools: list[str] = []
_cached_tools_at: float = 0.0

DEFAULT_CORS_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"
raw_cors = os.getenv("CORS_ORIGINS", DEFAULT_CORS_ORIGINS)
allowed_origins = [origin.strip().rstrip("/") for origin in raw_cors.split(",") if origin.strip()]
if not allowed_origins:
    allowed_origins = ["http://localhost:5173", "http://127.0.0.1:5173"]

app = FastAPI(
    title="YouTube Audience Research AI",
    version="0.1.0",
    description="Local FastAPI backend connected to the YouTube MCP Server via official MCP SDK.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

mcp_client = YouTubeMCPClient()


def _read_gemini_env() -> tuple[bool, str]:
    """Read Gemini configuration from env without importing google-genai."""
    load_dotenv(dotenv_path=ENV_PATH, override=False)
    configured = bool(os.getenv("GEMINI_API_KEY", "").strip())
    model = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL
    return configured, model


@app.get("/api/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Verify backend, MCP server tool discovery (cached), and API key presence without exposing secrets."""
    global _cached_tools, _cached_tools_at
    now = time.monotonic()
    if not _cached_tools or (now - _cached_tools_at) > HEALTH_CACHE_TTL_SECONDS:
        try:
            _cached_tools = await mcp_client.list_available_tools()
            _cached_tools_at = now
        except Exception:
            _cached_tools = []

    gemini_configured, gemini_model = _read_gemini_env()

    return HealthResponse(
        status="ok",
        mcp_server_path_exists=mcp_client.server_path.exists(),
        mcp_tools_available=_cached_tools,
        youtube_api_configured=is_youtube_api_configured(),
        gemini_configured=gemini_configured,
        gemini_model=gemini_model,
        analysis_engine="gemini_llm" if gemini_configured else "keyword_baseline",
    )


@app.post("/api/analyze", response_model=AnalyzeResponse)
async def analyze_video(request: AnalyzeRequest) -> AnalyzeResponse:
    """Fetch live YouTube data through the MCP server and run audience research analysis."""
    try:
        bundle = await mcp_client.fetch_research_bundle(
            video_url=request.video_url,
            max_comments=request.max_comments,
        )
    except MCPDataError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Failed to communicate with local YouTube MCP server ({type(exc).__name__}).",
        ) from exc

    raw_video = bundle["video"]
    stats = raw_video.get("statistics") or {}
    video_info = VideoInfo(
        video_id=raw_video.get("video_id", ""),
        url=raw_video.get("url", request.video_url),
        title=raw_video.get("title") or "Untitled Video",
        channel_name=raw_video.get("channel_name") or "Unknown Channel",
        channel_id=raw_video.get("channel_id"),
        published_at=raw_video.get("published_at"),
        duration_formatted=raw_video.get("duration_formatted"),
        view_count=stats.get("view_count"),
        like_count=stats.get("like_count"),
        comment_count=stats.get("comment_count"),
    )

    raw_channel = bundle.get("channel")
    channel_info = (
        ChannelInfo(
            channel_id=raw_channel.get("channel_id", ""),
            channel_name=raw_channel.get("channel_name") or video_info.channel_name,
            custom_url=raw_channel.get("custom_url"),
            subscriber_count=raw_channel.get("subscriber_count"),
            subscriber_count_hidden=bool(raw_channel.get("subscriber_count_hidden", False)),
            total_views=raw_channel.get("total_views"),
            video_count=raw_channel.get("video_count"),
        )
        if raw_channel
        else None
    )

    comments = bundle.get("comments", [])
    warnings = list(bundle.get("warnings", []))
    del bundle
    gemini_configured, gemini_model = _read_gemini_env()
    fallback_used = False

    if gemini_configured:
        from backend.gemini_analyzer import GeminiAnalyzer, GeminiAnalyzerError

        try:
            analysis = GeminiAnalyzer(model=gemini_model).analyze(
                video_title=video_info.title,
                comments=comments,
                options=request.options,
            )
        except GeminiAnalyzerError as exc:
            from backend.analyzer import KeywordBaselineAnalyzer

            fallback_used = True
            warnings.append(f"Gemini analysis unavailable ({exc.message}); using KeywordBaselineAnalyzer fallback.")
            analysis = KeywordBaselineAnalyzer().analyze(
                video_title=video_info.title,
                comments=comments,
                options=request.options,
            )
    else:
        from backend.analyzer import KeywordBaselineAnalyzer

        warnings.append("GEMINI_API_KEY not configured; using KeywordBaselineAnalyzer.")
        analysis = KeywordBaselineAnalyzer().analyze(
            video_title=video_info.title,
            comments=comments,
            options=request.options,
        )

    del comments
    gc.collect()

    return AnalyzeResponse(
        data_source="live_mcp",
        is_mock=False,
        analysis_method=analysis["analysis_method"],
        analysis_model=analysis.get("analysis_model"),
        fallback_used=fallback_used,
        analysis_disclaimer=analysis["analysis_disclaimer"],
        video=video_info,
        channel=channel_info,
        comments_collected=analysis["comments_collected"],
        meaningful_comments_analysed=analysis["meaningful_comments_analysed"],
        audience_problems=analysis["audience_problems"],
        faqs=analysis["faqs"],
        feature_requests=analysis.get("feature_requests"),
        audience_sentiment=analysis["audience_sentiment"],
        content_gaps=analysis["content_gaps"],
        video_ideas=analysis["video_ideas"],
        warnings=warnings,
    )


@app.post("/api/demo", response_model=AnalyzeResponse)
async def analyze_demo() -> AnalyzeResponse:
    """Return an explicit mock demo dataset so users can preview the UI without API usage."""
    from backend.demo_data import build_demo_response

    return build_demo_response()
