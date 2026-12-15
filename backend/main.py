from typing import Literal

from fastapi import FastAPI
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
    response_model=AgentAPIResponse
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