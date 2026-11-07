"""
Anthropic backend: a forced tool call (tool_choice) whose input schema is the
target JSON Schema fragment, so the output shape is constrained at generation
time (C1) and checked again afterwards.
"""
from typing import Any, Dict, Optional

import anthropic

from .. import config

_client: Optional[anthropic.Anthropic] = None


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        if not config.ANTHROPIC_API_KEY:
            raise RuntimeError(
                "ANTHROPIC_API_KEY is not set. Export it or fill it into .env before running a live extraction."
            )
        _client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
    return _client


def extract_structured(
    system_prompt: str,
    user_prompt: str,
    tool_input_schema: Dict[str, Any],
    tool_name: str = "emit_extraction",
    temperature: float = 0.0,
    prior_error: Optional[str] = None,
) -> Dict[str, Any]:
    """Call Claude with a forced tool call whose input_schema is the target
    JSON Schema fragment. Returns the validated-by-construction tool input.
    `prior_error` carries a validator error back into the prompt for the
    bounded repair loop (C1)."""
    client = _get_client()
    messages = [{"role": "user", "content": user_prompt}]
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
    response = client.messages.create(
        model=config.CLAUDE_MODEL_SNAPSHOT,
        max_tokens=4096,
        temperature=temperature,
        system=system_prompt,
        messages=messages,
        tools=[
            {
                "name": tool_name,
                "description": "Emit the extracted, schema-conformant structured data.",
                "input_schema": tool_input_schema,
            }
        ],
        tool_choice={"type": "tool", "name": tool_name},
    )
    for block in response.content:
        if block.type == "tool_use" and block.name == tool_name:
            return block.input
    raise RuntimeError(f"Model did not return a tool_use block: {response.content}")
