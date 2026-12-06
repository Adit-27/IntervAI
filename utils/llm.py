"""
llm.py
Thin wrapper around the Google Gemini API used by IntervAI.

We deliberately keep this layer small: all "intelligence" comes from the
prompts in prompts.py. This module is only responsible for calling the
model and safely parsing its JSON output.
"""

import os
import json
import math
import re
import time

from google import genai
from google.genai import types

MODEL_NAME = "gemini-2.5-flash"  # verify current model name before final submission


class LLMError(Exception):
    """Raised when the Gemini API call or JSON parsing fails."""
    pass


def _require_score(data: dict, field: str, maximum: int) -> None:
    value = data.get(field)
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or not 0 <= value <= maximum
    ):
        raise LLMError(f"Gemini returned an invalid {field} score.")


def _require_string_list(data: dict, field: str) -> None:
    value = data.get(field)
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise LLMError(f"Gemini returned an invalid {field} list.")


def validate_question_response(data: dict) -> dict:
    if not isinstance(data.get("question"), str) or not data["question"].strip():
        raise LLMError("Gemini returned a question response without a question.")
    if not isinstance(data.get("focus_area", "General"), str):
        raise LLMError("Gemini returned an invalid focus area.")
    return data


def validate_evaluation_response(data: dict) -> dict:
    for field in ("overall_score", "relevance", "technical_accuracy", "completeness", "clarity"):
        _require_score(data, field, 10)
    for field in ("strengths", "weaknesses", "suggestions"):
        _require_string_list(data, field)
    if not isinstance(data.get("improved_answer"), str):
        raise LLMError("Gemini returned an invalid improved answer.")
    return data


def validate_report_response(data: dict) -> dict:
    _require_score(data, "overall_score", 100)
    categories = data.get("category_scores")
    if not isinstance(categories, dict) or not categories:
        raise LLMError("Gemini returned invalid category scores.")
    for category, score in categories.items():
        if not isinstance(category, str):
            raise LLMError("Gemini returned an invalid category name.")
        _require_score({"score": score}, "score", 10)
    for field in ("strong_areas", "weak_areas", "recommendations", "practice_topics"):
        _require_string_list(data, field)
    if not isinstance(data.get("summary"), str):
        raise LLMError("Gemini returned an invalid report summary.")
    return data


def _get_client():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise LLMError(
            "GEMINI_API_KEY is not set. Add it to a .env file "
            "(see .env.example) before running the app."
        )
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(api_version="v1beta"),
    )


def _extract_json(text: str) -> dict:
    """Strip markdown fences if present and parse JSON, with one repair attempt."""
    cleaned = text.strip()
    cleaned = re.sub(r"^\x60\x60\x60(json)?", "", cleaned.strip())
    cleaned = re.sub(r"\x60\x60\x60$", "", cleaned.strip())
    cleaned = cleaned.strip()

    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        # Try to salvage the first {...} block
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            try:
                parsed = json.loads(match.group(0))
            except json.JSONDecodeError:
                raise LLMError(f"Model did not return valid JSON:\n{text[:500]}")
        else:
            raise LLMError(f"Model did not return valid JSON:\n{text[:500]}")

    if not isinstance(parsed, dict):
        raise LLMError("Model response must be a JSON object.")
    return parsed


def generate_json(prompt: str, retries: int = 2, backoff_seconds: float = 2.0) -> dict:
    """
    Send a prompt to Gemini and return the parsed JSON response.
    Retries on transient API errors (rate limits, network issues).
    """
    client = _get_client()
    last_error = None

    for attempt in range(retries + 1):
        try:
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt,
                config={"response_mime_type": "application/json"},
            )
            return _extract_json(response.text)
        except LLMError:
            raise
        except Exception as exc:
            last_error = exc
            if attempt < retries:
                time.sleep(backoff_seconds * (attempt + 1))
            continue

    raise LLMError(f"Gemini API call failed after {retries + 1} attempts: {last_error}")
