from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import Depends, FastAPI, Header, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException

from app.database import get_db
from app.schemas import (
    ActionRequest,
    ErrorResponse,
    HealthResponse,
    HistoryResponse,
    TrainingRequestCreate,
    TrainingRequestList,
    TrainingRequestResponse,
)
from app.services import (
    create_request,
    get_history,
    get_request,
    list_requests,
    perform_action,
)
from app.states import ActionError

app = FastAPI(
    title="Корпоративное обучение",
    description="Программный интерфейс обработки заявок на обучение",
    version="1.0.0",
)


DB = Annotated[Session, Depends(get_db)]
Role = Annotated[str, Header(alias="X-Role", min_length=1, max_length=30)]
Actor = Annotated[str, Header(alias="X-Actor", min_length=1, max_length=150)]
API_PATH = "/api/v1/training-requests"


def error_response(status_code: int, code: str, detail: str):
    return JSONResponse(
        status_code=status_code,
        content={"error": code, "detail": detail},
    )


@app.exception_handler(ActionError)
async def action_error_handler(request: Request, exc: ActionError):
    return error_response(exc.status_code, exc.code, exc.detail)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    error = exc.errors()[0]
    field = ".".join(str(item) for item in error["loc"])

    return error_response(
        422, "validation_error", f"Ошибка валидации: {field} — {error['msg']}"
    )


@app.exception_handler(HTTPException)
async def http_error_handler(request: Request, exc: HTTPException):
    return error_response(exc.status_code, "http_error", str(exc.detail))


@app.exception_handler(Exception)
async def internal_error_handler(request: Request, exc: Exception):
    return error_response(500, "internal_error", "Внутренняя ошибка сервера")


@app.get(
    "/health",
    response_model=HealthResponse,
    responses={503: {"model": ErrorResponse}},
    summary="Проверка работоспособности приложения",
)
def health(db: DB):
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise ActionError(
            503, "database_unavailable", "База данных недоступна"
        ) from None

    return {"status": "ok", "db": "ok"}

@app.post(
    API_PATH,
    status_code=201,
    response_model=TrainingRequestResponse,
    responses={
        403: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
    summary="Создание заявки на обучение",
)
def create_training_request(
    data: TrainingRequestCreate,
    db: DB,
    role: Role,
    actor: Actor,
):
    return create_request(db, data.model_dump(), role, actor)

@app.get(
    API_PATH + "/{id}",
    response_model=TrainingRequestResponse,
    responses={
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
    summary="Получение заявки на обучение",
)
def get_training_request(id: UUID, db: DB):
    return get_request(db, id)

@app.get(
    API_PATH,
    response_model=TrainingRequestList,
    summary="Получение списка заявок на обучение",
    responses={422: {"model": ErrorResponse}},
)
def get_training_requests(
    db: DB,
    status: Annotated[list[str] | None, Query()] = None,
    created_from: date | None = None,
    created_to: date | None = None,
    employee_name: str | None = Query(None, min_length=1, max_length=150),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    return list_requests(
        db,
        status=status,
        created_from=created_from,
        created_to=created_to,
        employee_name=employee_name,
        limit=limit,
        offset=offset,
    )

@app.get(
    API_PATH + "/{id}/actions",
    response_model=list[str],
    summary="Получение доступных действий",
    responses={
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
)
def get_available_actions(id: UUID, db: DB, role: Role):
    request = get_request(db, id)
    return request.available_actions(role)

@app.post(
    API_PATH + "/{id}/actions/{action}",
    response_model=TrainingRequestResponse,
    summary="Выполнение действия над заявкой",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
)
def execute_action(
    id: UUID,
    action: str,
    body: ActionRequest,
    db: DB,
    role: Role,
    actor: Actor,
):
    data = body.model_dump(
        exclude={"comment"},
        exclude_none=True,
    )

    return perform_action(
        db,
        id,
        action,
        role,
        actor,
        data,
        body.comment,
    )

@app.get(
    API_PATH + "/{id}/history",
    response_model=list[HistoryResponse],
    summary="Получение истории действий по заявке",
    responses={
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
)
def get_request_history(id: UUID, db: DB):
    return get_history(db, id)