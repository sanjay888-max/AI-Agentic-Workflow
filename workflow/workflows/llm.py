"""
Shared Groq LLM helper used by all workflows.

Provides:
- Automatic loading of GROQ_API_KEY from .env
- `call_llm(...)` for standard and JSON-mode completions
- Simple exponential backoff retry on Groq 429 rate-limit errors
"""

import os
import time
from dotenv import load_dotenv
from groq import Groq, RateLimitError

# Load environment variables from .env (looks in current dir and parent dirs)
load_dotenv()


def get_client() -> Groq:
    """Create and return a Groq client using GROQ_API_KEY from the environment."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError(
            "GROQ_API_KEY is not set. Copy workflows/.env.example to workflows/.env "
            "and add your Groq API key."
        )
    return Groq(api_key=api_key)


def call_llm(
    system: str,
    user: str,
    model: str,
    temperature: float = 0.7,
    json_mode: bool = False,
    max_retries: int = 3,
) -> str:
    """
    Call the Groq chat completions API with simple retry/backoff for 429 rate limits.

    Args:
        system: System prompt defining the model's role/instructions.
        user: User prompt / input text.
        model: Model name (see config.py).
        temperature: Sampling temperature (0.0 = deterministic, 1.0 = creative).
        json_mode: If True, forces the model to output valid JSON.
        max_retries: Number of retries on 429 RateLimitError.

    Returns:
        The assistant's text response.
    """
    client = get_client()

    kwargs = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": temperature,
    }
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}

    for attempt in range(1, max_retries + 1):
        try:
            response = client.chat.completions.create(**kwargs)
            return response.choices[0].message.content or ""
        except RateLimitError as e:
            if attempt == max_retries:
                raise
            wait_seconds = 2 ** attempt  # 2s, 4s, 8s
            print(f"[llm.py] Rate limited (429). Retrying in {wait_seconds}s (attempt {attempt}/{max_retries})...")
            time.sleep(wait_seconds)
            # Re-raise if somehow exhausted
            _ = e

    return ""
