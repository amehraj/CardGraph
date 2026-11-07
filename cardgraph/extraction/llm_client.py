"""The one model call site the rest of the code imports; dispatches on config.LLM_BACKEND."""
from .. import config

if config.LLM_BACKEND == "local":
    from .local_client import extract_structured
else:
    from .claude_client import extract_structured

__all__ = ["extract_structured"]
