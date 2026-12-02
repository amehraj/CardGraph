"""Settings, read from the environment (.env at the project root)."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

# Model backend used by extraction/llm_client.py:
#   "local"  -> any OpenAI-compatible tool-calling server (Ollama /v1, vLLM, LM Studio, a hosted gateway)
#   "claude" -> the Anthropic API
LLM_BACKEND = os.environ.get("LLM_BACKEND", "local")
LOCAL_MODEL_BASE_URL = os.environ.get("LOCAL_MODEL_BASE_URL", "http://localhost:11434/v1")
LOCAL_MODEL_NAME = os.environ.get("LOCAL_MODEL_NAME", "qwen2.5:7b-instruct")
# `or`, not a get() default: a blank `LOCAL_MODEL_API_KEY=` line must also fall back,
# because the openai SDK rejects an empty api_key.
LOCAL_MODEL_API_KEY = os.environ.get("LOCAL_MODEL_API_KEY") or "local"
# Most requests per minute to the local backend's server (e.g. a free hosted tier); 0 = no limit.
LOCAL_MODEL_REQUESTS_PER_MINUTE = int(os.environ.get("LOCAL_MODEL_REQUESTS_PER_MINUTE") or "0")
# Some hosted models (reasoning models such as Claude Haiku 5.5 or GPT-6 luna) reject `temperature`.
# "false" leaves it out, so the provider's default sampling applies; anything else sends temperature 0.
LOCAL_MODEL_SEND_TEMPERATURE = (os.environ.get("LOCAL_MODEL_SEND_TEMPERATURE") or "true").strip().lower() != "false"
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL_SNAPSHOT = os.environ.get("CLAUDE_MODEL_SNAPSHOT") or "claude-sonnet-5-5"
ACTIVE_MODEL_SNAPSHOT = LOCAL_MODEL_NAME if LLM_BACKEND == "local" else CLAUDE_MODEL_SNAPSHOT

NEO4J_URI = os.environ.get("NEO4J_URI", "")
NEO4J_USERNAME = os.environ.get("NEO4J_USERNAME", "")
NEO4J_PASSWORD = os.environ.get("NEO4J_PASSWORD", "")

# C3: extraction runs per AI model / data card; 1 disables the repeat check.
K_RUN_CONSISTENCY = int(os.environ.get("K_RUN_CONSISTENCY") or "3")
# Rule translation: corrections after the first attempt (the error is shown to the model).
MAX_REPAIR_RETRIES = int(os.environ.get("MAX_REPAIR_RETRIES") or "2")

CORPUS_DIR = ROOT / "corpus"
