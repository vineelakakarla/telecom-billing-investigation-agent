import os
from secrets import compare_digest
from typing import Literal

from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field

from backend.telecom_billing_agent_litellm_app import (
    investigate_billing
)

from backend.response_schema import AgentAPIResponse


app = FastAPI(
    title="Telecom Billing Investigation Agent",
    description="Backend API for the telecom billing investigation agent",
    version="1.0.0"
)


api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_api_key(api_key: str | None = Depends(api_key_header)):
    expected = os.getenv("BILLING_API_KEY")
    if not expected:
        if os.getenv("RENDER") or os.getenv("REQUIRE_API_KEY") == "true":
            raise HTTPException(status_code=503, detail="API authentication is not configured")
        return
    if not api_key or not compare_digest(api_key.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


# ---------------------------------------------------------
# Request models
# ---------------------------------------------------------

class ChatMessage(BaseModel):

    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):

    message: str

    history: list[ChatMessage] = Field(
        default_factory=list
    )


# ---------------------------------------------------------
# Health check
# ---------------------------------------------------------

@app.get("/health")
def health_check():

    return {
        "status": "healthy"
    }


# ---------------------------------------------------------
# Chat endpoint
# ---------------------------------------------------------

@app.post(
    "/chat",
    response_model=AgentAPIResponse,
    dependencies=[Depends(require_api_key)]
)
def chat(request: ChatRequest):

    conversation_history = [
        message.model_dump()
        for message in request.history
    ]

    response = investigate_billing(
        user_input=request.message,
        history=conversation_history
    )

    return AgentAPIResponse(
        agent_type="BILLING_AGENT",
        data=response
    )