"""Local YouTube MCP Server using the official MCP Python SDK (v2.x) and YouTube Data API v3."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

import requests
from dotenv import load_dotenv
from mcp.server.mcpserver import MCPServer

# Load environment variables from the project's .env file without overriding OS env vars.
ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=ENV_PATH)

YOUTUBE_API_BASE_URL = "https://www.googleapis.com/youtube/v3"
REQUEST_TIMEOUT_SECONDS = 15
MAX_COMMENTS_LIMIT = 500
VIDEO_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{11}$")
DURATION_PATTERN = re.compile(
    r"^P(?:(?P<days>\d+)D)?(?:T(?:(?P<hours>\d+)H)?(?:(?P<minutes>\d+)M)?(?:(?P<seconds>\d+)S)?)?$"
)

mcp = MCPServer(
    name="youtube-mcp-server",
    instructions="Query YouTube video details, public comments, and channel details via YouTube Data API v3.",
)


def _get_api_key() -> str | None:
    """Return the configured YouTube Data API v3 key, or None if missing."""
    api_key = os.getenv("YOUTUBE_API_KEY", "").strip()
    return api_key or None


def _extract_video_id(video_url: str) -> str | None:
    """Extract and validate an 11-character YouTube video ID from a URL."""
    if not isinstance(video_url, str):
        return None
    raw = video_url.strip()
    if not raw:
        return None

    parsed = urlparse(raw)
    host = parsed.netloc.lower()
    if host.startswith("www."):
        host = host[4:]

    video_id: str | None = None
    if host == "youtu.be":
        path_parts = [part for part in parsed.path.split("/") if part]
        if path_parts:
            video_id = path_parts[0]
    elif host in {"youtube.com", "m.youtube.com", "music.youtube.com", "youtube-nocookie.com"}:
        if parsed.path == "/watch":
            video_id = parse_qs(parsed.query).get("v", [None])[0]
        else:
            path_parts = [part for part in parsed.path.split("/") if part]
            if len(path_parts) >= 2 and path_parts[0] in {"shorts", "embed", "live", "v"}:
                video_id = path_parts[1]

    if video_id and VIDEO_ID_PATTERN.match(video_id):
        return video_id
    return None


def _format_iso_duration(duration: str) -> str:
    """Convert an ISO 8601 YouTube duration (e.g. PT4M13S) into HH:MM:SS or MM:SS."""
    match = DURATION_PATTERN.match(duration or "")
    if not match:
        return duration
    days = int(match.group("days") or 0)
    hours = int(match.group("hours") or 0) + days * 24
    minutes = int(match.group("minutes") or 0)
    seconds = int(match.group("seconds") or 0)
    if hours > 0:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    return f"{minutes}:{seconds:02d}"


def _to_int(value: Any) -> int | None:
    """Safely convert a numeric string/value to int, returning None if unavailable."""
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _youtube_get(endpoint: str, params: dict[str, Any]) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Perform a GET request to YouTube Data API v3 with timeout and safe error handling."""
    api_key = _get_api_key()
    if not api_key:
        return None, {
            "error": "YOUTUBE_API_KEY is not configured. Add it to your local .env file and restart the server."
        }

    request_params = {**params, "key": api_key}
    url = f"{YOUTUBE_API_BASE_URL}/{endpoint}"

    try:
        response = requests.get(url, params=request_params, timeout=REQUEST_TIMEOUT_SECONDS)
    except requests.Timeout:
        return None, {"error": f"YouTube API request timed out after {REQUEST_TIMEOUT_SECONDS}s."}
    except requests.RequestException as exc:
        # Never log or return the raw exception message if it could contain query parameters.
        return None, {"error": f"Network error while calling YouTube API ({type(exc).__name__})."}

    if response.status_code == 200:
        try:
            return response.json(), None
        except ValueError:
            return None, {"error": "Received invalid JSON response from YouTube API."}

    error_reason = ""
    error_message = f"YouTube API returned HTTP {response.status_code}."
    try:
        payload = response.json()
        err = payload.get("error", {})
        if isinstance(err, dict):
            if err.get("message"):
                error_message = str(err["message"])
            errors_list = err.get("errors")
            if isinstance(errors_list, list) and errors_list:
                error_reason = str(errors_list[0].get("reason", ""))
    except ValueError:
        pass

    if error_reason in {"quotaExceeded", "dailyLimitExceeded"}:
        return None, {"error": "YouTube Data API quota exceeded. Please try again later.", "reason": error_reason}
    if error_reason == "commentsDisabled":
        return None, {"error": "Comments are disabled for this video.", "reason": error_reason}
    if error_reason in {"keyInvalid", "accessNotConfigured"}:
        return None, {"error": f"YouTube API key configuration error: {error_message}", "reason": error_reason}

    return None, {"error": error_message, "status_code": response.status_code, "reason": error_reason or None}


@mcp.tool()
def get_video_details(video_url: str) -> dict[str, Any]:
    """Retrieve metadata, statistics, and duration for a YouTube video URL."""
    video_id = _extract_video_id(video_url)
    if not video_id:
        return {"error": "Invalid YouTube video URL. Provide a valid watch, youtu.be, shorts, live, or embed URL."}

    data, err = _youtube_get(
        "videos",
        {
            "part": "snippet,contentDetails,statistics",
            "id": video_id,
        },
    )
    if err:
        return err

    items = (data or {}).get("items", [])
    if not items:
        return {"error": f"Video not found or unavailable for ID '{video_id}'."}

    item = items[0]
    snippet = item.get("snippet", {})
    content_details = item.get("contentDetails", {})
    statistics = item.get("statistics", {})
    iso_duration = content_details.get("duration", "")

    return {
        "video_id": video_id,
        "url": f"https://www.youtube.com/watch?v={video_id}",
        "title": snippet.get("title"),
        "description": snippet.get("description"),
        "channel_name": snippet.get("channelTitle"),
        "channel_id": snippet.get("channelId"),
        "published_at": snippet.get("publishedAt"),
        "duration": iso_duration,
        "duration_formatted": _format_iso_duration(iso_duration),
        "statistics": {
            "view_count": _to_int(statistics.get("viewCount")),
            "like_count": _to_int(statistics.get("likeCount")),
            "comment_count": _to_int(statistics.get("commentCount")),
        },
    }


@mcp.tool()
def get_video_comments(video_url: str, max_comments: int = 20) -> dict[str, Any]:
    """Retrieve public top-level comments for a YouTube video URL with pagination."""
    video_id = _extract_video_id(video_url)
    if not video_id:
        return {"error": "Invalid YouTube video URL. Provide a valid watch, youtu.be, shorts, live, or embed URL."}

    if not isinstance(max_comments, int) or max_comments < 1:
        return {"error": "max_comments must be a positive integer."}

    target_count = min(max_comments, MAX_COMMENTS_LIMIT)
    comments: list[dict[str, Any]] = []
    next_page_token: str | None = None

    while len(comments) < target_count:
        batch_size = min(100, target_count - len(comments))
        params: dict[str, Any] = {
            "part": "snippet",
            "videoId": video_id,
            "maxResults": batch_size,
            "textFormat": "plainText",
            "order": "relevance",
        }
        if next_page_token:
            params["pageToken"] = next_page_token

        data, err = _youtube_get("commentThreads", params)
        if err:
            if comments:
                return {
                    "video_id": video_id,
                    "count": len(comments),
                    "comments": comments,
                    "partial_error": err,
                }
            return err

        items = (data or {}).get("items", [])
        if not items:
            break

        for thread in items:
            top_comment = thread.get("snippet", {}).get("topLevelComment", {}).get("snippet", {})
            comments.append(
                {
                    "author": top_comment.get("authorDisplayName"),
                    "comment_text": top_comment.get("textDisplay"),
                    "likes": _to_int(top_comment.get("likeCount")) or 0,
                    "published_at": top_comment.get("publishedAt"),
                }
            )
            if len(comments) >= target_count:
                break

        next_page_token = (data or {}).get("nextPageToken")
        if not next_page_token:
            break

    return {
        "video_id": video_id,
        "requested_max_comments": max_comments,
        "returned_count": len(comments),
        "comments": comments,
    }


@mcp.tool()
def get_channel_details(channel_id: str) -> dict[str, Any]:
    """Retrieve public details and statistics for a YouTube channel ID."""
    if not isinstance(channel_id, str) or not channel_id.strip():
        return {"error": "channel_id must be a non-empty YouTube channel ID (e.g. 'UC_x5XG1OV2P6uZZ5FSM9Ttw')."}

    clean_channel_id = channel_id.strip()
    data, err = _youtube_get(
        "channels",
        {
            "part": "snippet,statistics",
            "id": clean_channel_id,
        },
    )
    if err:
        return err

    items = (data or {}).get("items", [])
    if not items:
        return {"error": f"Channel not found or unavailable for ID '{clean_channel_id}'."}

    item = items[0]
    snippet = item.get("snippet", {})
    statistics = item.get("statistics", {})
    hidden_subs = bool(statistics.get("hiddenSubscriberCount", False))

    return {
        "channel_id": item.get("id", clean_channel_id),
        "channel_name": snippet.get("title"),
        "description": snippet.get("description"),
        "custom_url": snippet.get("customUrl"),
        "published_at": snippet.get("publishedAt"),
        "subscriber_count": None if hidden_subs else _to_int(statistics.get("subscriberCount")),
        "subscriber_count_hidden": hidden_subs,
        "total_views": _to_int(statistics.get("viewCount")),
        "video_count": _to_int(statistics.get("videoCount")),
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")
