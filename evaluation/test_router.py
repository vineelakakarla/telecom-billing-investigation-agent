from copy import deepcopy
from litellm import Router
from backend.llm_router import router
from backend.llm_config import MODEL_LIST, FALLBACKS



def test_model(model_name):

    print("\n" + "=" * 60)
    print("Testing model group:", model_name)
    print("=" * 60)

    try:

        response = router.completion(
            model=model_name,
            messages=[
                {
                    "role": "user",
                    "content": "Respond with only the word SUCCESS."
                }
            ]
        )

        print("Actual model:", response.model)
        print("Response:", response.choices[0].message.content)
        print("Connectivity: SUCCESS")

    except Exception as error:

        print("Connectivity: FAILED")
        print("Error type:", type(error).__name__)

        if isinstance(error, NameError):
            print("Error details:", str(error))

def test_automatic_fallback():

    print("\n" + "=" * 60)
    print("Testing automatic fallback")
    print("=" * 60)

    test_models = deepcopy(MODEL_LIST)

    # Simulate Gemini authentication failure
    test_models[0]["litellm_params"]["api_key"] = (
        "invalid_test_key"
    )

    test_router = Router(
        model_list=test_models,
        fallbacks=FALLBACKS,
        num_retries=0
    )

    try:

        response = test_router.completion(
            model="telecom-agent",
            messages=[
                {
                    "role": "user",
                    "content": "Respond with only the word SUCCESS."
                }
            ]
        )

        print("Actual model:", response.model)
        print("Response:", response.choices[0].message.content)

        if "gpt-oss-120b" in response.model.lower():

            print("Automatic fallback: PASSED")

        else:

            print("Automatic fallback: NOT VERIFIED")

    except Exception as error:

        print("Automatic fallback: FAILED")
        print("Error type:", type(error).__name__)


if __name__ == "__main__":

    test_model("telecom-agent")

    test_model("telecom-agent-fallback")

    test_automatic_fallback()