"""
Centralized configuration for Groq models and API settings.

All workflows import model names from here so you can swap models
in one place without editing every script.
"""

# Small, fast model for cheap/simple steps (classification, guardrails, quick drafts)
SMALL_MODEL = "openai/gpt-oss-20b"

# Larger, more capable model for complex reasoning, synthesis, and coding
LARGE_MODEL = "openai/gpt-oss-120b"
