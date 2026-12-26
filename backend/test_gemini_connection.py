"""Minimal Gemini API connectivity test using the official google-genai SDK."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = PROJECT_ROOT / ".env"

PREFERRED_FLASH_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-3.1-flash-lite",
    "gemini-2.5-flash-lite",
]


def main() -> None:
    load_dotenv(dotenv_path=ENV_PATH)
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is missing in .env.")

    client = genai.Client(api_key=api_key)

    flash_models: list[str] = []
    for model in client.models.list():
        name = (model.name or "").removeprefix("models/")
        actions = getattr(model, "supported_actions", None) or []
        if "flash" in name.lower() and (not actions or "generateContent" in actions):
            flash_models.append(name)

    print("Available Flash models:", flash_models)
    if not flash_models:
        raise RuntimeError("No Gemini Flash models supporting generateContent were found for this API key.")

    selected_model = next(
        (candidate for candidate in PREFERRED_FLASH_MODELS if candidate in flash_models),
        flash_models[0],
    )
    print("Selected model:", selected_model)

    response = client.models.generate_content(
        model=selected_model,
        contents="Reply with exactly: GEMINI_API_OK",
    )
    print("API response:", (response.text or "").strip())


if __name__ == "__main__":
    main()
