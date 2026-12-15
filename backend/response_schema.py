from typing import Literal, Annotated
from decimal import Decimal
from uuid import uuid4

from pydantic import BaseModel, Field, ConfigDict


# ==================================================
# BASE MODEL
# ==================================================

class ResponseModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ==================================================
# COMMON RESPONSE MODELS
# ==================================================

class KnowledgeSection(ResponseModel):
    heading: str
    description: str | None = None
    points: list[str] = Field(default_factory=list)


class GeneralKnowledgeResponse(ResponseModel):
    response_type: Literal["GENERAL_KNOWLEDGE"]
    title: str
    answer: str
    sections: list[KnowledgeSection] = Field(default_factory=list)


class ClarificationResponse(ResponseModel):
    response_type: Literal["CLARIFICATION_REQUIRED"]
    message: str
    required_information: list[str] = Field(default_factory=list)


class ErrorResponse(ResponseModel):
    response_type: Literal["ERROR"]
    message: str


# ==================================================
# BILLING INVESTIGATION MODELS
# ==================================================

class BillingCharge(ResponseModel):
    description: str
    amount: Decimal


class BillingImpact(ResponseModel):
    currency: str
    total_bill: Decimal | None = None
    charges: list[BillingCharge] = Field(default_factory=list)
    explanation: str | None = None


class BillComparison(ResponseModel):
    currency: str
    current_bill: Decimal
    previous_bill: Decimal
    explanation: str | None = None

    @property
    def difference(self) -> Decimal:
        return self.current_bill - self.previous_bill


class InvestigationDetails(ResponseModel):
    investigation_summary: str
    root_cause: str
    evidence: list[str] = Field(default_factory=list)


class BillingInvestigationResponse(InvestigationDetails):
    response_type: Literal["BILLING_INVESTIGATION"]
    billing_impact: BillingImpact | None = None
    comparison: BillComparison | None = None
    next_action: str | None = None


# ==================================================
# CUSTOMER COMPLAINT INVESTIGATION MODELS
# ==================================================

class PreviousComplaint(ResponseModel):
    complaint_id: str
    category: str
    status: str
    summary: str | None = None


class OutageInformation(ResponseModel):
    outage_detected: bool | None = None
    outage_id: str | None = None
    description: str | None = None
    estimated_resolution: str | None = None


class EscalationRecommendation(ResponseModel):
    required: bool
    reason: str | None = None
    recommended_team: str | None = None


class ComplaintInvestigationResponse(InvestigationDetails):
    response_type: Literal["COMPLAINT_INVESTIGATION"]

    category: str

    previous_complaints: list[PreviousComplaint] | None = None

    outage_information: OutageInformation | None = None

    billing_investigation: BillingInvestigationResponse | None = None

    recommended_action: Literal[
        "RESOLVE",
        "IN_PROGRESS",
        "ESCALATE"
    ]

    escalation: EscalationRecommendation | None = None

    customer_response: str


# ==================================================
# UNIFIED AGENT RESPONSE
# ==================================================

AgentResponse = Annotated[
    GeneralKnowledgeResponse
    | BillingInvestigationResponse
    | ComplaintInvestigationResponse
    | ClarificationResponse
    | ErrorResponse,
    Field(discriminator="response_type")
]


# ==================================================
# API RESPONSE METADATA
# ==================================================

class ComplaintContext(ResponseModel):
    complaint_id: str
    customer_id: str
    priority: str


class AgentAPIResponse(ResponseModel):
    schema_version: Literal["1.0"] = "1.0"

    request_id: str = Field(
        default_factory=lambda: str(uuid4())
    )

    agent_type: Literal[
        "BILLING_AGENT",
        "COMPLAINT_AGENT"
    ]

    complaint_context: ComplaintContext | None = None

    data: AgentResponse