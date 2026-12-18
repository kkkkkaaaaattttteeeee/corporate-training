from uuid import UUID

from sqlalchemy.orm import Session

from app.models import RequestHistory, TrainingRequest
from app.states import ActionError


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