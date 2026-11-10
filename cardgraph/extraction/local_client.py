"""
Local-model backend: same extract_structured(...) signature as
claude_client.py, implemented against the OpenAI-compatible chat-completions
+ tool-calling API that Ollama (/v1), vLLM, LM Studio and hosted gateways speak.
Swapping backends is a setting (LLM_BACKEND=local), not a code change: the rest
of the code imports extraction/llm_client.py, never this module directly.

Ollama: its default context window depends on the machine (4k tokens below
24 GiB VRAM, see docs.ollama.com/context-length) and longer prompts are cut
silently; start it with OLLAMA_CONTEXT_LENGTH set (e.g. 32768) for long cards.
"""
import json
from typing import Any, Dict, Optional

from openai import OpenAI

from .. import config

_client: Optional[OpenAI] = None
MAX_RETRIES = 6


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        # 6 retries instead of the SDK's 2: a free hosted tier answers a burst of calls with
        # rate-limit errors, and the SDK waits longer before each retry.
        _client = OpenAI(base_url=config.LOCAL_MODEL_BASE_URL, api_key=config.LOCAL_MODEL_API_KEY, max_retries=MAX_RETRIES)
    return _client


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
        response = client.chat.completions.create(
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
