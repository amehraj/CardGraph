"""
Local-model backend: same extract_structured(...) signature as
claude_client.py, implemented against the OpenAI-compatible chat-completions
+ tool-calling API that Ollama (/v1), vLLM, LM Studio and hosted gateways speak.
Swapping backends is a setting (LLM_BACKEND=local), not a code change: the rest
of the code imports extraction/llm_client.py, never this module directly.

Ollama: its default context window depends on the machine (4k tokens below
24 GiB VRAM, see docs.ollama.com/context-length) and longer prompts are cut
silently; start it with OLLAMA_CONTEXT_LENGTH set (e.g. 32768) for long cards.

Rate limit: with LOCAL_MODEL_REQUESTS_PER_MINUTE > 0, at most that many requests are
sent in any 60 seconds (a sliding window); the next one waits. Retries are made here,
not by the SDK (its own retries would bypass the window): up to MAX_RETRIES after a
rate-limit, connection, timeout or server error, each waiting longer and each counted. When
the server says how long to wait (Retry-After), that wait is used; a wait longer than
MAX_RETRY_WAIT (e.g. a daily quota) fails at once instead of retrying in vain.
The window is per process: the loader and the interface running at the same time each
count their own requests.
"""
import json
import time
from collections import deque
from typing import Any, Callable, Deque, Dict, Optional

import openai
from openai import OpenAI

from .. import config

_client: Optional[OpenAI] = None
MAX_RETRIES = 6
MAX_RETRY_WAIT = 120.0  # seconds; a server asking for longer is not a passing rate limit
# Per-request timeout; the SDK default (600 s) let one stalled request hang a load for half an hour.
# A timeout is a connection error, so it is retried like one.
REQUEST_TIMEOUT = 180.0
_RETRYABLE = (openai.RateLimitError, openai.APIConnectionError, openai.InternalServerError)  # timeouts are connection errors


class RateLimiter:
    """At most `per_minute` calls in any 60 seconds; 0 means no limit."""

    def __init__(self, per_minute: int, clock: Callable[[], float] = time.monotonic, sleep: Callable[[float], None] = time.sleep):
        self.per_minute, self._clock, self._sleep = per_minute, clock, sleep
        self._sent: Deque[float] = deque()

    def wait(self) -> None:
        if self.per_minute <= 0:
            return
        while True:
            now = self._clock()
            while self._sent and now - self._sent[0] >= 60.0:
                self._sent.popleft()
            if len(self._sent) < self.per_minute:
                self._sent.append(now)
                return
            self._sleep(60.0 - (now - self._sent[0]) + 0.05)


_limiter = RateLimiter(config.LOCAL_MODEL_REQUESTS_PER_MINUTE)


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(base_url=config.LOCAL_MODEL_BASE_URL, api_key=config.LOCAL_MODEL_API_KEY, max_retries=0,
                         timeout=REQUEST_TIMEOUT)
    return _client


def _retry_after(exc: Exception) -> Optional[float]:
    """Seconds the server asked to wait (Retry-After-Ms or Retry-After in seconds), if it said."""
    response = getattr(exc, "response", None)
    headers = getattr(response, "headers", None) or {}
    for name, scale in (("retry-after-ms", 0.001), ("retry-after", 1.0)):
        try:
            return float(headers[name]) * scale
        except (KeyError, TypeError, ValueError):
            continue
    return None


def _create(client: OpenAI, sleep: Callable[[float], None] = time.sleep, **request):
    """One chat completion, through the rate limiter, retried on transient errors."""
    for attempt in range(MAX_RETRIES + 1):
        _limiter.wait()
        try:
            return client.chat.completions.create(**request)
        except _RETRYABLE as exc:
            hint = _retry_after(exc)
            if attempt == MAX_RETRIES or (hint is not None and hint > MAX_RETRY_WAIT):
                raise
            sleep(hint if hint is not None else min(2 ** attempt, 60))


def extract_structured(
    system_prompt: str,
    user_prompt: str,
    tool_input_schema: Dict[str, Any],
    tool_name: str = "emit_extraction",
    temperature: float = 0.0,
    prior_error: Optional[str] = None,
) -> Dict[str, Any]:
    client = _get_client()
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
    if prior_error:
        messages.append(
            {
                "role": "user",
                "content": (
                    "Your previous output failed schema validation with this error:\n"
                    f"{prior_error}\n"
                    "Call the tool again with a corrected input that satisfies the schema exactly."
                ),
            }
        )
    tools = [
        {
            "type": "function",
            "function": {
                "name": tool_name,
                "description": "Emit the extracted, schema-conformant structured data.",
                "parameters": tool_input_schema,
            },
        }
    ]
    tool_choice = {"type": "function", "function": {"name": tool_name}}

    # Smaller local models occasionally reply with plain text instead of
    # honoring a forced tool_choice. One retry with an explicit reminder
    # recovers most of these; a second consecutive failure is a genuine
    # error the caller should see rather than silently swallow.
    last_message = None
    for attempt in range(2):
        response = _create(
            client,
            model=config.LOCAL_MODEL_NAME,
            temperature=temperature,
            messages=messages,
            tools=tools,
            tool_choice=tool_choice,
        )
        message = response.choices[0].message
        if message.tool_calls:
            call = message.tool_calls[0]
            return json.loads(call.function.arguments)
        last_message = message
        messages = messages + [
            {
                "role": "user",
                "content": f"You must call the {tool_name} tool -- do not reply with plain text. Call it now.",
            }
        ]
    raise RuntimeError(f"Model did not return a tool call after retry: {last_message}")
