MODEL_LIST = [
    {
        "model_name": "telecom-agent",
        "litellm_params": {
            "model": "gemini/gemini-flash-lite-latest"
        }
    },
    {
        "model_name": "telecom-agent-fallback",
        "litellm_params": {
            "model": "groq/openai/gpt-oss-120b"
        }
    }
]
FALLBACKS = [
    {
        "telecom-agent": ["telecom-agent-fallback"]
    }
]

"""{
        "model_name": "telecom-agent",
        "litellm_params": {
            "model": "anthropic/claude-sonnet-4-5-20250929",
            "api_key": "os.environ/ANTHROPIC_API_KEY"
        }
    }"""