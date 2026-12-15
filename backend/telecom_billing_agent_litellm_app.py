import json
import logging

from pydantic import TypeAdapter, ValidationError

from .llm_router import router
from .tools import LITELLM_TOOLS, execute_tool
from .prompts import BILLING_AGENT_INSTRUCTIONS
from .response_schema import AgentResponse, ErrorResponse


logger = logging.getLogger(__name__)

response_validator = TypeAdapter(AgentResponse)

MAX_TOOL_ROUNDS = 10


def validate_response(content: str) -> AgentResponse:
    """
    Parse and validate the final LLM response.
    """

    return response_validator.validate_json(content)


def investigate_billing(user_input: str,  history: list[dict] | None = None) -> AgentResponse:
    """
    Process a user request using the LiteLLM Router
    and available telecom billing tools.
    """

    messages = [
    {
        "role": "system",
        "content": BILLING_AGENT_INSTRUCTIONS
    }
    ]

    if history:
        messages.extend(history[-20:])

    messages.append(
        {
            "role": "user",
            "content": user_input
        }
    )

    try:

        # Initial LLM request
        response = router.completion(
            model="telecom-agent",
            messages=messages,
            tools=LITELLM_TOOLS
        )

        tool_rounds = 0

        # Execute requested tools
        while response.choices[0].message.tool_calls:

            if tool_rounds >= MAX_TOOL_ROUNDS:
                return ErrorResponse(
                    response_type="ERROR",
                    message=(
                        "The investigation could not be completed "
                        "within the allowed processing limit."
                    )
                )

            tool_rounds += 1

            assistant_message = response.choices[0].message

            messages.append({
                "role": "assistant",
                "content": assistant_message.content,
                "tool_calls": assistant_message.tool_calls
            })

            for tool_call in assistant_message.tool_calls:

                try:

                    result = execute_tool(
                        tool_call.function.name,
                        json.loads(tool_call.function.arguments)
                    )

                except Exception:

                    logger.exception(
                        "Billing tool execution failed: %s",
                        tool_call.function.name
                    )

                    result = {
                        "status": "ERROR",
                        "message": (
                            "The requested billing information "
                            "could not be retrieved."
                        )
                    }

                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(result)
                })

            response = router.completion(
                model="telecom-agent",
                messages=messages,
                tools=LITELLM_TOOLS
            )

        # Extract final LLM response
        content = response.choices[0].message.content

        try:

            return validate_response(content)

        except ValidationError:

            logger.warning(
                "Invalid structured response. Retrying once."
            )

            messages.append({
                "role": "assistant",
                "content": content or ""
            })

            messages.append({
                "role": "user",
                "content": (
                    "Reformat your previous response into valid JSON "
                    "matching the response schema in the system "
                    "instructions. Preserve the investigation findings "
                    "and retrieved evidence. Do not invent information. "
                    "Return only the JSON object."
                )
            })

            retry_response = router.completion(
                model="telecom-agent",
                messages=messages
            )

            try:

                return validate_response(
                    retry_response.choices[0].message.content
                )

            except ValidationError:

                logger.warning(
                    "Structured response validation failed after retry."
                )

                return ErrorResponse(
                    response_type="ERROR",
                    message=(
                        "The investigation response could not be "
                        "processed correctly. Please try again."
                    )
                )

    except Exception:

        logger.exception("Billing investigation failed")

        return ErrorResponse(
            response_type="ERROR",
            message=(
                "The billing investigation service is temporarily "
                "unavailable. Please try again later."
            )
        )