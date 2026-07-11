"""
Thin wrapper around IBM watsonx.ai's Granite foundation model.

Rationale for wrapping rather than calling the SDK directly from every
agent: it gives us one place to (a) handle credential absence during
local development, (b) enforce consistent generation parameters across
agents, (c) retry transient failures, and (d) swap models later without
touching agent code.
"""

import logging
import time

from flask import current_app

logger = logging.getLogger(__name__)

_model = None  # lazily-initialised singleton

_OFFLINE_STUB = (
    "[Offline mode — configure WATSONX_API_KEY and WATSONX_PROJECT_ID "
    "in your .env to get live Granite responses]\n\n"
    "Here is a placeholder answer based on your question: {tail}"
)

_FRIENDLY_TIMEOUT_MSG = (
    "The IBM watsonx service is taking longer than expected to respond. "
    "Please try again in a moment."
)
_FRIENDLY_AUTH_MSG = (
    "I couldn't authenticate with the IBM watsonx service. Please check "
    "that WATSONX_API_KEY and WATSONX_PROJECT_ID are set correctly."
)
_FRIENDLY_GENERIC_MSG = (
    "I ran into an issue reaching the IBM watsonx service. "
    "Please try again in a moment."
)


def _get_model():
    """Build (once) and return the watsonx ModelInference client.

    Returns None (never raises) when credentials are absent or the SDK
    fails to initialise, so callers can fall back to the offline stub
    instead of crashing the request.
    """
    global _model
    if _model is not None:
        return _model

    api_key = current_app.config["WATSONX_API_KEY"]
    project_id = current_app.config["WATSONX_PROJECT_ID"]

    if not api_key or not project_id:
        logger.warning(
            "WATSONX_API_KEY / WATSONX_PROJECT_ID not set — "
            "falling back to offline stub responses."
        )
        return None

    try:
        from ibm_watsonx_ai import Credentials
        from ibm_watsonx_ai.foundation_models import ModelInference

        credentials = Credentials(
            url=current_app.config["WATSONX_URL"],
            api_key=api_key,
        )

        _model = ModelInference(
            model_id=current_app.config["WATSONX_MODEL_ID"],
            credentials=credentials,
            project_id=project_id,
        )
        return _model
    except Exception:
        logger.exception("Failed to initialise the watsonx ModelInference client.")
        return None


def _classify_error(exc: Exception) -> str:
    """Best-effort classification so the fallback message matches the failure."""
    message = str(exc).lower()
    if "timeout" in message or "timed out" in message:
        return "timeout"
    if any(term in message for term in ("401", "403", "unauthorized", "authentication", "api key")):
        return "auth"
    return "generic"


def generate(prompt: str, max_new_tokens: int = 600, temperature: float = 0.4) -> str:
    """
    Send a prompt to Granite and return the generated text.

    Falls back to a clearly-labelled offline stub when credentials are
    absent, so the rest of the app (and demo recordings) still work
    without a live IBM Cloud account. Transient failures (timeouts,
    connection resets) are retried with backoff before giving up.
    """
    model = _get_model()

    if model is None:
        return _OFFLINE_STUB.format(tail=prompt[-300:])

    max_retries = current_app.config.get("WATSONX_MAX_RETRIES", 2)
    backoff = current_app.config.get("WATSONX_RETRY_BACKOFF_SECONDS", 1.5)

    params = {
        "max_new_tokens": max_new_tokens,
        "temperature": temperature,
        "repetition_penalty": 1.1,
    }

    last_exc = None
    for attempt in range(max_retries + 1):
        try:
            response = model.generate_text(prompt=prompt, params=params)
            text = (response or "").strip()
            if not text:
                logger.warning("watsonx returned an empty response for a prompt; treating as failure.")
                raise ValueError("empty response from watsonx")
            return text
        except Exception as exc:  # noqa: BLE001 — any SDK/network error is retried, then surfaced safely
            last_exc = exc
            error_kind = _classify_error(exc)
            logger.warning(
                "watsonx generation attempt %s/%s failed (%s): %s",
                attempt + 1, max_retries + 1, error_kind, exc,
            )
            # Auth failures won't fix themselves on retry — fail fast.
            if error_kind == "auth":
                break
            if attempt < max_retries:
                time.sleep(backoff * (attempt + 1))

    logger.exception("watsonx generation failed after retries: %s", last_exc)
    error_kind = _classify_error(last_exc) if last_exc else "generic"
    if error_kind == "timeout":
        return _FRIENDLY_TIMEOUT_MSG
    if error_kind == "auth":
        return _FRIENDLY_AUTH_MSG
    return _FRIENDLY_GENERIC_MSG
