import json
import logging

from pydantic import TypeAdapter, ValidationError

from .llm_router import router
from .tools import LITELLM_TOOLS, execute_tool
from .prompts import INVESTIGATION_INSTRUCTIONS, RESPONSE_FORMAT_INSTRUCTIONS
from .response_schema import BillingAgentResponse, ErrorResponse

logger = logging.getLogger(__name__)
MODEL_NAME = "telecom-agent"
MAX_TOOL_ROUNDS = 10
MAX_HISTORY_MESSAGES = 20

response_validator = TypeAdapter(BillingAgentResponse)
RESPONSE_SCHEMA = json.dumps(response_validator.json_schema(), separators=(",", ":"), ensure_ascii=False)


def compact_json(value):
    return json.dumps(value, default=str, separators=(",", ":"), ensure_ascii=False)


def log_usage(stage, response):
    usage = getattr(response, "usage", None)
    logger.info("%s model=%s prompt_tokens=%s completion_tokens=%s total_tokens=%s",
                stage, getattr(response, "model", "unknown"),
                getattr(usage, "prompt_tokens", None),
                getattr(usage, "completion_tokens", None),
                getattr(usage, "total_tokens", None))


def validate_response(content: str) -> BillingAgentResponse:
    return response_validator.validate_json(content)


def normalize_history(history: list[dict] | None) -> list[dict]:
    messages = []
    for message in history or []:
        role = message.get("role")
        content = message.get("content")
        if role not in ("user", "assistant") or content is None:
            continue
        if not isinstance(content, str):
            content = compact_json(content)
        if content.strip():
            messages.append({"role": role, "content": content})
    return messages[-MAX_HISTORY_MESSAGES:]


def run_investigation(user_input: str, history: list[dict] | None = None) -> dict:
    context = normalize_history(history)
    messages = [{"role": "system", "content": INVESTIGATION_INSTRUCTIONS}]
    messages.extend(context)
    messages.append({"role": "user", "content": user_input})
    evidence = []
    logger.info("Stage 1 started; history messages: %d", len(context))

    for round_number in range(MAX_TOOL_ROUNDS + 1):
        response = router.completion(
            model=MODEL_NAME, messages=messages,
            tools=LITELLM_TOOLS, tool_choice="auto"
        )
        log_usage("Stage 1", response)
        choice = response.choices[0]
        assistant = choice.message
        calls = assistant.tool_calls or []
        if not calls:
            if choice.finish_reason == "length":
                raise RuntimeError("Investigation output truncated")
            findings = assistant.content
            if not findings or not findings.strip():
                raise RuntimeError("Investigation returned no findings")
            return {"user_query": user_input, "findings": findings, "retrieved_evidence": evidence}
        if round_number == MAX_TOOL_ROUNDS:
            raise RuntimeError("Maximum tool rounds exceeded")
        messages.append({
            "role": "assistant", "content": assistant.content,
            "tool_calls": [call.model_dump(exclude_none=True) for call in calls]
        })
        for call in calls:
            name = call.function.name
            logger.info("Executing tool: %s", name)
            try:
                arguments = json.loads(call.function.arguments)
                result = execute_tool(name, arguments)
            except Exception:
                logger.exception("Tool execution failed: %s", name)
                result = {"status": "ERROR", "message": "Requested information could not be retrieved."}
            entry = {"tool": name, "result": result}
            if entry not in evidence:
                evidence.append(entry)
            messages.append({"role": "tool", "tool_call_id": call.id,
                             "content": compact_json(result)})
    raise RuntimeError("Investigation did not complete")


def generate_structured_response(investigation: dict) -> BillingAgentResponse:
    messages = [
        {"role": "system", "content": RESPONSE_FORMAT_INSTRUCTIONS +
         "\n\nRESPONSE SCHEMA:\n" + RESPONSE_SCHEMA},
        {"role": "user", "content": compact_json(investigation)}
    ]
    for attempt in range(2):
        response = router.completion(
            model=MODEL_NAME, messages=messages,
            response_format={"type": "json_object"}
        )
        log_usage("Stage 2", response)
        choice = response.choices[0]
        content = choice.message.content or ""
        try:
            if choice.finish_reason == "length" or choice.message.tool_calls:
                raise ValueError("Incomplete or unexpected formatting output")
            validated = validate_response(content)
            logger.info("Stage 2 validated: %s", validated.response_type)
            return validated
        except (ValidationError, ValueError):
            logger.warning("Stage 2 validation failed; attempt %d", attempt + 1)
            if attempt == 0:
                messages.extend([
                    {"role": "assistant", "content": content},
                    {"role": "user", "content": "Correct the response to match the schema. Preserve all source facts and return only JSON."}
                ])
    return ErrorResponse(response_type="ERROR", message="The response could not be processed correctly. Please try again.")


def investigate_billing(user_input: str, history: list[dict] | None = None) -> BillingAgentResponse:
    try:
        investigation = run_investigation(user_input, history)
        return generate_structured_response(investigation)
    except Exception:
        logger.exception("Billing request failed")
        return ErrorResponse(response_type="ERROR", message="The billing service is temporarily unavailable. Please try again later.")
