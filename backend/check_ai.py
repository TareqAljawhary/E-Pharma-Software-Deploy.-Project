"""Check that the AI assistant can reach Claude with the key in backend/.env.

Run from the backend folder (with the venv active):   python check_ai.py

It sends ONE short test question (costs well under 1 cent) and tells you in plain
words what is wrong if it doesn't work. It never prints your key.
"""
import sys

import anthropic

from app.core.config import get_settings
from app.services.ai_assistant import build_messages


def main() -> int:
    s = get_settings()
    if not s.llm_api_key:
        print("NO KEY: LLM_API_KEY is empty in backend\\.env, so the assistant runs in offline mode.")
        print("Put your key after LLM_API_KEY= in backend\\.env (no spaces, no quotes), save, and run this again.")
        return 1
    if not s.llm_api_key.startswith("sk-ant-"):
        print("WARNING: the key does not start with sk-ant-  Did you copy the whole key?")

    print(f"Testing model {s.llm_model} with your key (ending ...{s.llm_api_key[-4:]}) ...")
    client = anthropic.Anthropic(api_key=s.llm_api_key, timeout=s.llm_timeout_seconds, max_retries=1)
    system, messages = build_messages(
        "Test Paracetamol 500 mg",
        "Paracetamol is used to treat pain and fever. Adults: 1-2 tablets every 4-6 hours.",
        "What is it used for?",
    )
    try:
        r = client.beta.messages.create(
            model=s.llm_model, max_tokens=2000, system=system, messages=messages,
            output_config={"effort": s.llm_effort},
            betas=["server-side-fallback-2026-07-01"], fallbacks="default",
        )
    except anthropic.AuthenticationError:
        print("FAILED: the key is wrong or was deleted. Create a new key at "
              "https://platform.claude.com/keys/api-keys and paste it again.")
        return 1
    except anthropic.PermissionDeniedError as e:
        print(f"FAILED: this key may not use {s.llm_model}. Details: {e.message}")
        return 1
    except anthropic.NotFoundError:
        print(f"FAILED: the model name '{s.llm_model}' is not known. Set LLM_MODEL=claude-opus-5-5 in backend\\.env.")
        return 1
    except anthropic.RateLimitError:
        print("FAILED: too many requests right now (rate limit). Wait a minute and try again.")
        return 1
    except anthropic.BadRequestError as e:
        msg = str(e.message)
        if "credit" in msg.lower() or "billing" in msg.lower():
            print("FAILED: your Claude Console account has no credit. In https://platform.claude.com "
                  "open Settings > Billing, buy a little credit (5 USD is plenty), and try again.")
        else:
            print(f"FAILED: the request was refused: {msg}")
        return 1
    except anthropic.APIStatusError as e:
        print(f"FAILED: Claude API error {e.status_code}: {e.message}")
        return 1
    except anthropic.APIConnectionError:
        print("FAILED: could not reach api.anthropic.com. Check your internet connection or firewall/VPN.")
        return 1

    text = "".join(b.text for b in r.content if b.type == "text").strip()
    if r.stop_reason == "refusal" or not text:
        print(f"The API answered but gave no text (stop reason: {r.stop_reason}). Try again.")
        return 1
    print("\nSUCCESS! Claude answered:\n")
    print(text)
    print("\nThe AI assistant is ready. Restart uvicorn if it is running, then ask a question on a product page.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
