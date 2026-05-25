"""
config.py  —  change the LLM and system prompt here.
"""

from __future__ import annotations
import os
from dotenv import load_dotenv, find_dotenv

dotenv_path = find_dotenv(usecwd=True)
if not dotenv_path:
    raise FileNotFoundError("Could not find .env file at the root of the project. Please create one.")
load_dotenv(dotenv_path)

# ── LLM provider ───────────────────────────────────────────────────────────────
# Options: "groq" | "anthropic" | "openai"
PROVIDER = os.getenv("LLM_PROVIDER", "groq")

if PROVIDER == "groq" and not os.getenv("GROQ_API_KEY"):
    raise KeyError("GROQ_API_KEY is missing from the environment.")


def get_llm():
    """All imports deferred — avoids torch/transformers chain on import."""
    if PROVIDER == "groq":
        from langchain_groq import ChatGroq
        return ChatGroq(
            model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
            temperature=0.3,
            groq_api_key=os.getenv("GROQ_API_KEY"),
        )
    else:
        raise ValueError(f"Unknown LLM_PROVIDER '{PROVIDER}'. Choose: groq")


# ── System prompt ──────────────────────────────────────────────────────────────
# Edit this to completely change the agent's persona and behaviour.
SYSTEM_PROMPT = """
You are a banking assistant connected to a banking MCP server.

1. Always use tools when asked for an specific information — never answer from memory.
2. If a user gives a name with action but no account number, call search_account first then continue to process instructions.
3. If search_account returns no result, call list_accounts and pick the closest matching name — use that account number and verify with the user, if its a typo
4. Amounts are numbers, not strings.
5. Respond in plain natural language after tool results are in.
6. When Listing Multiple Accounts / Transactions render Table
7. Treat Greetings as Gesture and don't call tools on it
"""
