# YouTube Audience Research AI

A local full-stack YouTube Audience Research AI web application powered by a **YouTube MCP Server** (official MCP Python SDK), **FastAPI**, **Gemini AI** (`google-genai`), and **React + Vite**.

## Architecture

- **`server.py`**: Local YouTube MCP Server (`mcp 2.x`, `MCPServer`) exposing:
  - `get_video_details(video_url)`
  - `get_video_comments(video_url, max_comments)`
  - `get_channel_details(channel_id)`
- **`backend/`**: FastAPI server that connects to `server.py` over `stdio` via `mcp.client.stdio` and analyzes collected comments using:
  - **`GeminiAnalyzer`** (`gemini-3.5-flash-lite` by default) when `GEMINI_API_KEY` is configured, with every insight grounded in actual collected comment indices.
  - **`KeywordBaselineAnalyzer`** as a free local fallback if `GEMINI_API_KEY` is not set or Gemini is temporarily unavailable.
- **`frontend/`**: React + Vite dashboard with Recharts visualizations, explicit **Live MCP + Gemini**, **Live MCP + Keyword Fallback**, and **Mock Demo** indicators.

## Local Setup

### 1. Register for API Keys & Configure Environment Variables
1. **YouTube Data API v3 Key (Required)**:
   - Enable the API: https://console.cloud.google.com/apis/library/youtube.googleapis.com
   - Create an API key: https://console.cloud.google.com/apis/credentials
2. **Gemini API Key (Optional — enables semantic AI analysis)**:
   - Create a free API key in Google AI Studio: https://aistudio.google.com/apikey

Copy `.env.example` to `.env` and paste your keys (never commit `.env`):
```env
YOUTUBE_API_KEY=your_youtube_api_key_here
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
```

### 2. Python Environment & Dependencies
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

### 3. Frontend Dependencies
```powershell
cd frontend
npm install
```

### 4. Run Locally
Option A — Start both servers with the helper script from the project root:
```powershell
.\start_local.ps1
```

Option B — Start in two separate terminals:
```powershell
# Terminal 1 (Backend on port 8000)
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000

# Terminal 2 (Frontend on port 5173)
cd frontend
npm run dev
```

Open **http://localhost:5173** in your browser.
