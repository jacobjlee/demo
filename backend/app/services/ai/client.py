import os, json, time
import requests

# Auto-detect: if OPENAI_API_KEY is set, use OpenAI API; otherwise use LLM_API_BASE
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
if OPENAI_API_KEY:
    # Use OpenAI API if OPENAI_API_KEY is configured
    LLM_API_BASE = "https://api.openai.com/v1"
    LLM_API_KEY = OPENAI_API_KEY
    LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")  # Default to OpenAI model
else:
    # Fallback to custom LLM gateway
    LLM_API_BASE = os.getenv("LLM_API_BASE", "http://localhost:8001/v1")
    LLM_API_KEY = os.getenv("LLM_API_KEY", "")
    LLM_MODEL = os.getenv("LLM_MODEL", "gpt-like-model")

# Increased timeout for complex operations like packing optimization
# Packing optimization can take longer due to multiple outfits analysis
LLM_TIMEOUT_S = float(os.getenv("LLM_TIMEOUT_S", "30.0"))  # Increased from 8s to 30s for travel/packing operations

class LLMError(RuntimeError): ...

class LLMClient:
    def __init__(self, base=None, model=None, key=None, timeout=None):
        # Use provided values or fall back to env defaults
        self.base = base if base is not None else LLM_API_BASE
        self.model = model if model is not None else LLM_MODEL
        self.key = key if key is not None else LLM_API_KEY
        self.timeout = timeout if timeout is not None else LLM_TIMEOUT_S
        
        # Log which API is being used
        if self.base.startswith("https://api.openai.com"):
            print(f"[LLM] Using OpenAI API with model: {self.model}")
        else:
            print(f"[LLM] Using custom LLM gateway: {self.base} (model: {self.model})")

    def json_chat(self, system_prompt: str, user_prompt: str, response_schema_hint: str) -> dict:
        """Ask the LLM to return JSON. response_schema_hint describes the expected JSON shape."""
        headers = {"Authorization": f"Bearer {self.key}"} if self.key else {}
        body = {
            "model": self.model,
            "messages": [
                {"role":"system","content": system_prompt},
                {"role":"user","content": f"{user_prompt}\n\nReturn ONLY valid JSON matching:\n{response_schema_hint}"}
            ],
        }
        
        # For OpenAI API, add response_format for better JSON parsing
        if self.base.startswith("https://api.openai.com"):
            body["response_format"] = {"type": "json_object"}
        
        try:
            r = requests.post(f"{self.base}/chat/completions", json=body, headers=headers, timeout=self.timeout)
            r.raise_for_status()
            content = r.json()["choices"][0]["message"]["content"]
            # Try to parse as JSON
            return json.loads(content)
        except Exception as e:
            raise LLMError(str(e)) from e

llm = LLMClient()
