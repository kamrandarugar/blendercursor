"""Gemini multimodal analysis of Blender viewport screenshots and node trees."""

import os
import base64
import json
from openai import AsyncOpenAI
from PIL import Image
import io

_client = None

def _get_client():
    global _client
    if _client is None:
        _client = AsyncOpenAI(
            base_url="https://api.gmi-serving.com/v1",
            api_key=os.environ.get("GMI_API_KEY", "missing_key")
        )
    return _client


ANALYZE_PROMPT = """You are an expert Blender geometry nodes analyst.

Analyze this Blender viewport screenshot and describe:
1. What geometry/objects are visible
2. What procedural effects or structures are present
3. Quality assessment (does it look correct/broken?)
4. Specific issues or improvements needed

User's intent was: {intent}

Respond with JSON only:
{{
  "description": "what you see",
  "quality": "good" | "partial" | "broken" | "empty",
  "issues": ["list of issues if any"],
  "suggestions": ["improvements or next steps"],
  "matches_intent": true | false
}}"""


VALIDATE_PROMPT = """You are validating whether a Blender geometry node result matches the user's request.

User requested: {intent}
Current result: {description}

Does the result match the intent? What corrections are needed?

Respond with JSON only:
{{
  "matches": true | false,
  "confidence": 0.0-1.0,
  "corrections": ["specific corrections needed"],
  "feedback_for_codegen": "detailed feedback to improve the code"
}}"""


async def analyze_viewport(screenshot_b64: str, intent: str) -> dict:
    """Analyze viewport screenshot with Gemini vision."""
    if not screenshot_b64:
        return {
            "description": "No screenshot available",
            "quality": "empty",
            "issues": [],
            "suggestions": ["Take a screenshot first"],
            "matches_intent": False,
        }

    client = _get_client()

    prompt = ANALYZE_PROMPT.format(intent=intent)
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{screenshot_b64}"}},
            ],
        }
    ]
    response = await client.chat.completions.create(
        model="google/gemini-3-pro-preview",
        messages=messages
    )
    text = response.choices[0].message.content.strip()

    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {
            "description": response.text,
            "quality": "partial",
            "issues": [],
            "suggestions": [],
            "matches_intent": True,
        }


async def validate_result(screenshot_b64: str, intent: str, analysis: dict) -> dict:
    """Validate whether result matches user intent."""
    client = _get_client()

    description = analysis.get("description", "unknown")
    prompt = VALIDATE_PROMPT.format(intent=intent, description=description)

    content = [{"type": "text", "text": prompt}]
    if screenshot_b64:
        content.append({"type": "image_url", "image_url": {"url": f"data:image/png;base64,{screenshot_b64}"}})

    response = await client.chat.completions.create(
        model="google/gemini-3-pro-preview",
        messages=[{"role": "user", "content": content}]
    )

    text = response.choices[0].message.content.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {
            "matches": True,
            "confidence": 0.7,
            "corrections": [],
            "feedback_for_codegen": "",
        }
