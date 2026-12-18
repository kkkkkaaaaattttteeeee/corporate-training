from uuid import UUID

from sqlalchemy.orm import Session

from app.models import RequestHistory, TrainingRequest
from app.states import ActionError, STATES

from datetime import UTC, date, datetime, time

from sqlalchemy import func, select

def add_history(
    db: Session,
    request: TrainingRequest,
    action: str,
    role: str,
    actor: str,
    from_status: str | None = None,
    comment: str | None = None,
) -> None:
    history = RequestHistory(
        request_id=request.id,
        action=action,
        from_status=from_status,
        to_status=request.status,
        actor_role=role,
        actor=actor,
        comment=comment,
    )

    db.add(history)


def create_request(
    db: Session,
    data: dict,
    role: str,
    actor: str,
) -> TrainingRequest:
    if role != "manager":
        raise ActionError(
            403, "forbidden", "Создать заявку может только руководитель"
        )

    with db.begin():
        request = TrainingRequest(
            employee_name=data["employee_name"],
            course_name=data["course_name"],
            training_center=data["training_center"],
            course_cost=data["course_cost"],
        )

        db.add(request)
        db.flush()

        add_history(db, request, "create", role, actor)

    return request

def perform_action(
    db: Session,
    request_id: UUID,
    action: str,
    role: str,
    actor: str,
    data: dict,
    comment: str | None = None,
) -> TrainingRequest:
    with db.begin():
        request = db.get(
            TrainingRequest,
            request_id,
            with_for_update=True,
            populate_existing=True,
        )

        if request is None:
            raise ActionError(
                404, "not_found", "Заявка не найдена"
            )

        from_status = request.status

        request.perform_action(action, role, data)

        add_history(
            db, request, action, role, actor, from_status, comment
        )

    return request

def get_request(db: Session, request_id: UUID) -> TrainingRequest:
    request = db.get(TrainingRequest, request_id)

    if request is None:
        raise ActionError(404, "not_found", "Заявка не найдена")

    return request

def list_requests(
    db: Session,
    status: list[str] | None = None,
    created_from: date | None = None,
    created_to: date | None = None,
    employee_name: str | None = None,
    limit: int = 20,
    offset: int = 0,
):
    filters = []

    if status:
        if not set(status).issubset(STATES):
            raise ActionError(422, "validation_error", "Некорректный статус")

        filters.append(TrainingRequest.status.in_(status))

    if created_from and created_to and created_from > created_to:
        raise ActionError(422, "validation_error", "Некорректный период")

    if created_from:
        filters.append(
            TrainingRequest.created_at >= datetime.combine(
                created_from, time.min, UTC
            )
        )

    if created_to:
        filters.append(
            TrainingRequest.created_at <= datetime.combine(
                created_to, time.max, UTC
            )
        )

    if employee_name:
        filters.append(
            TrainingRequest.employee_name.icontains(
                employee_name.strip(), autoescape=True
            )
        )

    total = db.scalar(
        select(func.count()).select_from(TrainingRequest).where(*filters)
    )

    items = db.scalars(
        select(TrainingRequest)
        .where(*filters)
        .order_by(TrainingRequest.created_at.desc(), TrainingRequest.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()

    return {"items": items, "total": total}

def get_history(db: Session, request_id: UUID):
    get_request(db, request_id)

    return db.scalars(
        select(RequestHistory)
        .where(RequestHistory.request_id == request_id)
        .order_by(RequestHistory.occurred_at)
    ).all()