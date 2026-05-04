"""
BH Land Group — Model Client
Primary: Anthropic (claude-sonnet-4-6 for work, claude-haiku-4-5 for routing)
Fallback: OpenAI (gpt-4o-mini) if Anthropic unavailable
All LLM calls go through this module.
"""
import os
from dotenv import load_dotenv

load_dotenv()

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

WORK_MODEL = "claude-sonnet-4-6"
ROUTE_MODEL = "claude-haiku-4-5"
FALLBACK_MODEL = "gpt-4o-mini"


def call_llm(messages: list, task_type: str = "work", max_tokens: int = 4096) -> str:
    """
    Route LLM calls based on task type.
    task_type="route" uses Haiku for fast classification.
    task_type="work" uses Sonnet with OpenAI fallback.
    """
    if task_type == "route":
        try:
            return _call_anthropic(messages, ROUTE_MODEL, max_tokens)
        except Exception as e:
            return f"[model_client] Routing failed — Anthropic unavailable ({e}). Cannot classify task."

    try:
        return _call_anthropic(messages, WORK_MODEL, max_tokens)
    except Exception as e:
        if not OPENAI_API_KEY:
            return (
                f"[model_client] Anthropic unavailable ({e}) and no OPENAI_API_KEY set. "
                "Cannot process request. Please check your API keys in .env."
            )
        print(f"[model_client] Anthropic unavailable ({e}), falling back to OpenAI")
        try:
            return _call_openai(messages, FALLBACK_MODEL, max_tokens)
        except Exception as fallback_err:
            return (
                f"[model_client] Both Anthropic and OpenAI failed. "
                f"Anthropic: {e} | OpenAI: {fallback_err}"
            )


def _call_anthropic(messages: list, model: str, max_tokens: int) -> str:
    """Call Anthropic API."""
    import anthropic

    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    system_msg = None
    api_messages = []
    for msg in messages:
        if msg["role"] == "system":
            system_msg = msg["content"]
        else:
            api_messages.append(msg)

    kwargs = {
        "model": model,
        "max_tokens": max_tokens,
        "messages": api_messages,
    }
    if system_msg:
        kwargs["system"] = system_msg

    response = client.messages.create(**kwargs)
    return response.content[0].text


def _call_openai(messages: list, model: str, max_tokens: int) -> str:
    """Call OpenAI API as fallback."""
    from openai import OpenAI

    client = OpenAI(api_key=OPENAI_API_KEY)

    response = client.chat.completions.create(
        model=model,
        messages=messages,
        max_tokens=max_tokens,
    )
    return response.choices[0].message.content
