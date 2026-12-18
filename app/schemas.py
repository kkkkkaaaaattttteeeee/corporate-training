from datetime import date, datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


Money = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]


class HealthResponse(BaseModel):
    status: str
    db: str


class ErrorResponse(BaseModel):
    error: str
    detail: str


class TrainingRequestCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    employee_name: str = Field(min_length=1, max_length=150)
    course_name: str = Field(min_length=1, max_length=200)
    training_center: str = Field(min_length=1, max_length=200)
    course_cost: Money


class TrainingRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    number: str
    status: str
    created_at: datetime
    updated_at: datetime
    employee_name: str
    course_name: str
    training_center: str
    course_cost: Decimal
    available_budget: Decimal | None
    start_date: date | None
    end_date: date | None
    dates_confirmed: bool | None


class TrainingRequestList(BaseModel):
    items: list[TrainingRequestResponse]
    total: int


class ActionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    comment: str | None = None
    employee_name: str | None = Field(default=None, min_length=1, max_length=150)
    course_name: str | None = Field(default=None, min_length=1, max_length=200)
    training_center: str | None = Field(default=None, min_length=1, max_length=200)
    course_cost: Money | None = None
    available_budget: Money | None = None
    start_date: date | None = None
    end_date: date | None = None


class HistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    request_id: UUID
    action: str
    from_status: str | None
    to_status: str
    actor_role: str
    actor: str
    comment: str | None
    occurred_at: datetime