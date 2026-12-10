import os

# --- LLM ---
LLM_MODEL = os.environ.get("AGENT_MODEL", "llama3.2")
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")

# --- agent loop ---
# Each model call is one step (decide -> tool -> decide -> answer is 2 calls).
MAX_MODEL_CALLS = int(os.environ.get("AGENT_MAX_MODEL_CALLS", "6"))
