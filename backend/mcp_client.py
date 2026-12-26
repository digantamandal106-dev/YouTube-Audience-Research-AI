"""Official MCP SDK stdio client connecting the FastAPI backend to server.py."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import get_default_environment, stdio_client

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MCP_SERVER_PATH = PROJECT_ROOT / "server.py"
ENV_PATH = PROJECT_ROOT / ".env"


class MCPDataError(Exception):
    """Raised when the MCP server returns a structured API or validation error."""

    def __init__(self, message: str, status_code: int = 400, reason: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.reason = reason


def _parse_tool_json(result: Any) -> dict[str, Any]:
    """Extract JSON payload from an MCP CallToolResult."""
    if not result or not getattr(result, "content", None):
        raise MCPDataError("MCP server returned an empty response.", status_code=502)

    raw_text = getattr(result.content[0], "text", "")
    if not raw_text:
        raise MCPDataError("MCP server returned non-text content.", status_code=502)

    try:
        parsed = json.loads(raw_text)
    except ValueError as exc:
        raise MCPDataError("MCP server returned invalid JSON.", status_code=502) from exc

    if not isinstance(parsed, dict):
        raise MCPDataError("Unexpected response format from MCP server.", status_code=502)
    return parsed


def _raise_if_tool_error(payload: dict[str, Any]) -> None:
    """Convert an MCP tool error dict into an appropriate MCPDataError."""
    if "error" not in payload:
        return

    error_msg = str(payload["error"])
    reason = payload.get("reason")
    api_status = payload.get("status_code")

    if reason == "commentsDisabled":
        raise MCPDataError("Comments are disabled on this video, so audience comment analysis cannot run.", status_code=422, reason=reason)
    if reason in {"quotaExceeded", "dailyLimitExceeded"}:
        raise MCPDataError("YouTube Data API quota exceeded. Please try again later.", status_code=429, reason=reason)
    if reason in {"keyInvalid", "accessNotConfigured"} or "not configured" in error_msg.lower():
        raise MCPDataError(error_msg, status_code=503, reason=reason)
    if "not found" in error_msg.lower() or "unavailable" in error_msg.lower() or api_status == 404:
        raise MCPDataError(error_msg, status_code=404, reason=reason)

    raise MCPDataError(error_msg, status_code=400, reason=reason)


def _unwrap_exception_group(exc: BaseException) -> BaseException:
    """Recursively unwrap ExceptionGroup to surface the underlying cause."""
    while isinstance(exc, BaseExceptionGroup) and exc.exceptions:
        mcp_err = next((e for e in exc.exceptions if isinstance(e, MCPDataError)), None)
        exc = mcp_err if mcp_err is not None else exc.exceptions[0]
    return exc


def is_youtube_api_configured() -> bool:
    """Check whether YOUTUBE_API_KEY is set in environment or .env without exposing it."""
    load_dotenv(dotenv_path=ENV_PATH, override=False)
    return bool(os.getenv("YOUTUBE_API_KEY", "").strip())


class YouTubeMCPClient:
    """Async client that communicates with the local YouTube MCP Server over stdio."""

    def __init__(self, python_executable: str | None = None, server_path: Path | None = None) -> None:
        self.python_executable = python_executable or sys.executable
        self.server_path = server_path or MCP_SERVER_PATH

    def _server_params(self) -> StdioServerParameters:
        if not self.server_path.exists():
            raise MCPDataError(f"MCP server file not found at {self.server_path}.", status_code=500)
        load_dotenv(dotenv_path=ENV_PATH, override=False)
        env = get_default_environment()
        for key in ("YOUTUBE_API_KEY", "PYTHONUNBUFFERED"):
            val = os.environ.get(key)
            if val:
                env[key] = val
        return StdioServerParameters(
            command=self.python_executable,
            args=[str(self.server_path)],
            env=env,
            cwd=str(PROJECT_ROOT),
        )

    async def list_available_tools(self) -> list[str]:
        """Connect to server.py over stdio and return exposed tool names."""
        try:
            async with stdio_client(self._server_params()) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    tools_result = await session.list_tools()
                    return [tool.name for tool in tools_result.tools]
        except BaseException as exc:
            unwrapped = _unwrap_exception_group(exc)
            if isinstance(unwrapped, MCPDataError):
                raise unwrapped from exc
            raise unwrapped

    async def fetch_research_bundle(self, video_url: str, max_comments: int) -> dict[str, Any]:
        """Fetch video details, channel details, and comments via the MCP server."""
        warnings: list[str] = []
        video_data: dict[str, Any] = {}
        channel_data: dict[str, Any] | None = None
        comments_data: dict[str, Any] = {}

        try:
            async with stdio_client(self._server_params()) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()

                    # 1. Video details
                    video_res = await session.call_tool("get_video_details", {"video_url": video_url})
                    video_data = _parse_tool_json(video_res)

                    if "error" not in video_data:
                        # 2. Channel details (non-fatal if unavailable)
                        channel_id = video_data.get("channel_id")
                        if channel_id:
                            channel_res = await session.call_tool("get_channel_details", {"channel_id": channel_id})
                            parsed_channel = _parse_tool_json(channel_res)
                            if "error" in parsed_channel:
                                warnings.append(f"Channel details unavailable: {parsed_channel['error']}")
                            else:
                                channel_data = parsed_channel

                        # 3. Video comments
                        comments_res = await session.call_tool(
                            "get_video_comments",
                            {"video_url": video_url, "max_comments": max_comments},
                        )
                        comments_data = _parse_tool_json(comments_res)
        except BaseException as exc:
            unwrapped = _unwrap_exception_group(exc)
            if isinstance(unwrapped, MCPDataError):
                raise unwrapped from exc
            raise unwrapped

        # Raise tool-level errors outside the AnyIO TaskGroup context.
        _raise_if_tool_error(video_data)
        _raise_if_tool_error(comments_data)

        if "partial_error" in comments_data:
            partial_err = comments_data["partial_error"]
            warnings.append(f"Partial comments collected: {partial_err.get('error', 'API limit reached')}")

        return {
            "video": video_data,
            "channel": channel_data,
            "comments": comments_data.get("comments", []),
            "warnings": warnings,
        }
