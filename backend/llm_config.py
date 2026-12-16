import os
from pathlib import Path
from dotenv import load_dotenv

ENV_PATH = Path(__file__).resolve().parents[1] / ".env"

load_dotenv(ENV_PATH, override=True)

MODEL_LIST = [
    {
        "model_name": "telecom-agent",
        "litellm_params": {
            "model": "gemini/gemini-flash-lite-latest",
            "api_key": os.environ["GEMINI_API_KEY"]
        }
    },
    {
        "model_name": "telecom-agent-openrouter",
        "litellm_params": {
            "model": "openrouter/openrouter/free",
            "api_key": os.getenv("OPENROUTER_API_KEY"),
            "extra_body": {
                "provider": {
                    "require_parameters": True
                }
            }
        }
    },
    {
        "model_name": "telecom-agent-fallback",
        "litellm_params": {
            "model": "groq/openai/gpt-oss-120b",
            "api_key": os.environ["GROQ_API_KEY"]
        }
    }
]
FALLBACKS = [
    {
        "telecom-agent": ["telecom-agent-openrouter", "telecom-agent-fallback"]
    }
]

"""{
        "model_name": "telecom-agent",
        "litellm_params": {
            "model": "anthropic/claude-sonnet-4-5-20250929",
            "api_key": "os.environ/ANTHROPIC_API_KEY"
        }
    }"""