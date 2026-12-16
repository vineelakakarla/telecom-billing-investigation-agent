from typing import Literal, Annotated
from decimal import Decimal
from uuid import uuid4

from pydantic import BaseModel, Field, ConfigDict, model_validator


class ResponseModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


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


# Generic entity retrieval
EntityType = Literal[
    "CUSTOMER", "ACCOUNT", "PRODUCT", "BILL", "BILL_ITEM",
    "BILLING_EVENT", "MIXED"
]
EntityValue = str | bool | int | Decimal | None


class EntityAttribute(ResponseModel):
    label: str
    value: EntityValue


class EntityGroup(ResponseModel):
    title: str
    attributes: list[EntityAttribute] = Field(default_factory=list)
    columns: list[str] = Field(default_factory=list)
    records: list[list[EntityValue]] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_records(self):
        if self.records and not self.columns:
            raise ValueError("Records require columns")
        if len(set(self.columns)) != len(self.columns):
            raise ValueError("Column names must be unique")
        if any(len(row) != len(self.columns) for row in self.records):
            raise ValueError("Each record must match the number of columns")
        return self


class EntityDetailsResponse(ResponseModel):
    response_type: Literal["ENTITY_DETAILS"]
    entity_type: EntityType
    title: str
    summary: str | None = None
    groups: list[EntityGroup] = Field(default_factory=list)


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
    recommended_action: Literal["RESOLVE", "IN_PROGRESS", "ESCALATE"]
    escalation: EscalationRecommendation | None = None
    customer_response: str


BillingAgentResponse = Annotated[
    GeneralKnowledgeResponse | EntityDetailsResponse |
    BillingInvestigationResponse | ClarificationResponse | ErrorResponse,
    Field(discriminator="response_type")
]

AgentResponse = Annotated[
    GeneralKnowledgeResponse | EntityDetailsResponse |
    BillingInvestigationResponse | ComplaintInvestigationResponse |
    ClarificationResponse | ErrorResponse,
    Field(discriminator="response_type")
]


class ComplaintContext(ResponseModel):
    complaint_id: str
    customer_id: str
    priority: str


class AgentAPIResponse(ResponseModel):
    schema_version: Literal["1.0"] = "1.0"
    request_id: str = Field(default_factory=lambda: str(uuid4()))
    agent_type: Literal["BILLING_AGENT", "COMPLAINT_AGENT"]
    complaint_context: ComplaintContext | None = None
    data: AgentResponse
