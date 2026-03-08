"""Gemini-powered intent classifier and context extractor."""

import os
import json
from openai import AsyncOpenAI


INTENT_PROMPT = """You are an AI assistant specialized in Blender geometry nodes.

Classify the user's intent and extract key information.

Respond with valid JSON only, no markdown:
{{
  "intent": "create" | "edit" | "question" | "undo" | "explain",
  "summary": "one-line description of what the user wants",
  "geometry_type": "what kind of geometry/effect (e.g. 'building facade', 'terrain', 'scatter')",
  "parameters": {{
    "key": "value"
  }},
  "complexity": "simple" | "medium" | "complex",
  "search_query": "best query string to search Blender docs for this"
}}

User message: {message}
Current node tree context: {context}
"""


async def classify_intent(message: str, node_context: dict | None = None) -> dict:
    client = AsyncOpenAI(
        base_url="https://api.gmi-serving.com/v1",
        api_key=os.environ.get("GMI_API_KEY", "missing_key")
    )
    context_str = json.dumps(node_context, indent=2) if node_context else "empty scene"

    prompt = INTENT_PROMPT.format(message=message, context=context_str)

    response = await client.chat.completions.create(
        model="google/gemini-3-pro-preview",
        messages=[{"role": "user", "content": prompt}]
    )
    text = response.choices[0].message.content.strip()

    # Strip markdown fences if present
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {
            "intent": "create",
            "summary": message,
            "geometry_type": "geometry",
            "parameters": {},
            "complexity": "medium",
            "search_query": f"Blender geometry nodes {message}",
        }
