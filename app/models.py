from datetime import date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Numeric,
    Sequence,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base

from app.states import STATES, State


request_number_seq = Sequence("request_number_seq", metadata=Base.metadata)


class TrainingRequest(Base):
    __tablename__ = "training_requests"

    __table_args__ = (
        CheckConstraint(
            "status IN ('draft', 'on_review', 'on_approval', 'checked', "
            "'awaiting_response', 'response_overdue', 'enrolled', "
            "'rejected', 'cancelled')"
        ),
        CheckConstraint("course_cost >= 0"),
        CheckConstraint("available_budget >= 0"),
        CheckConstraint("end_date >= start_date"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)

    number: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        server_default=func.concat("TR-", request_number_seq.next_value()),
    )

    status: Mapped[str] = mapped_column(
        String(30), default="draft", index=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    employee_name: Mapped[str] = mapped_column(String(150))
    course_name: Mapped[str] = mapped_column(String(200))
    training_center: Mapped[str] = mapped_column(String(200))
    course_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2))

    available_budget: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    start_date: Mapped[date | None]
    end_date: Mapped[date | None]
    dates_confirmed: Mapped[bool | None]

    @property
    def state(self) -> State:
        return STATES[self.status]()

    def available_actions(self, role: str) -> list[str]:
        return self.state.available_actions(role)

    def perform_action(self, action: str, role: str, data: dict) -> None:
        self.state.execute(self, action, role, data)

class RequestHistory(Base):
    __tablename__ = "request_history"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)

    request_id: Mapped[UUID] = mapped_column(
        ForeignKey("training_requests.id"), index=True
    )

    action: Mapped[str] = mapped_column(String(50))
    from_status: Mapped[str | None] = mapped_column(String(30))
    to_status: Mapped[str] = mapped_column(String(30))
    actor_role: Mapped[str] = mapped_column(String(30))
    actor: Mapped[str] = mapped_column(String(150))
    comment: Mapped[str | None] = mapped_column(Text)

    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )