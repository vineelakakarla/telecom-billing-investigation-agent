import os
import litellm

from dotenv import load_dotenv

load_dotenv(override=True)


def test_model(model_name, api_key):

    print("\n" + "=" * 60)
    print("Testing model:", model_name)
    print("=" * 60)

    if not api_key:
        print("API key is missing.")
        return

    try:

        response = litellm.completion(
            model=model_name,
            api_key=api_key,
            messages=[
                {
                    "role": "user",
                    "content": "Respond with only the word SUCCESS."
                }
            ],
            num_retries=0
        )

        print("Actual model:", response.model)
        print("Response:", response.choices[0].message.content)
        print("Connectivity: SUCCESS")

    except Exception as error:

        print("Connectivity: FAILED")
        print("Error type:", type(error).__name__)

        error_message = str(error).replace(
            api_key, "[REDACTED]"
        )

        print("Error details:", error_message)


if __name__ == "__main__":

    test_model(
        "gemini/gemini-flash-lite-latest",
        os.getenv("GEMINI_API_KEY")
    )

    test_model(
        "groq/openai/gpt-oss-120b",
        os.getenv("GROQ_API_KEY")
    )