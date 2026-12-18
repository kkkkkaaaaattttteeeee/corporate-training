from typing import ClassVar


class ActionError(Exception):
    def __init__(self, status_code: int, code: str, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.code = code
        self.detail = detail

def set_dates(request, data: dict) -> None:
    start_date = data.get("start_date")
    end_date = data.get("end_date")

    if not start_date or not end_date or end_date < start_date:
        raise ActionError(
            422, "invalid_dates", "Некорректные даты обучения"
        )

    request.start_date = start_date
    request.end_date = end_date
    request.dates_confirmed = None

class State:
    actions: ClassVar[dict[str, str]] = {}

    def available_actions(self, role: str) -> list[str]:
        return [
            action
            for action, allowed_role in self.actions.items()
            if allowed_role == role
        ]

    def check_action(self, action: str, role: str) -> None:
        if action not in self.actions:
            raise ActionError(
                409, "invalid_action", "Действие недоступно в текущем состоянии"
            )

        if self.actions[action] != role:
            raise ActionError(
                403, "forbidden", "Недостаточно прав для выполнения действия"
            )

    def execute(self, request, action: str, role: str, data: dict) -> None:
        self.check_action(action, role)
        getattr(self, action)(request, data)

class Draft(State):
    actions: ClassVar[dict[str, str]] = {"submit": "manager"}

    def submit(self, request, data: dict) -> None:
        fields = (
            "employee_name",
            "course_name",
            "training_center",
            "course_cost",
        )

        for field in fields:
            if field in data:
                setattr(request, field, data[field])

        if (
            not request.employee_name
            or not request.course_name
            or not request.training_center
            or request.course_cost is None
            or request.course_cost < 0
        ):
            raise ActionError(
                422, "invalid_data", "Некорректные данные заявки"
            )

        request.status = "on_review"

class OnReview(State):
    actions: ClassVar[dict[str, str]] = {
        "return_for_revision": "hr",
        "propose_dates": "hr",
    }

    def return_for_revision(self, request, data: dict) -> None:
        request.status = "draft"

    def propose_dates(self, request, data: dict) -> None:
        set_dates(request, data)
        request.status = "on_approval"

class OnApproval(State):
    actions: ClassVar[dict[str, str]] = {
        "set_budget": "hr",
        "confirm_dates": "employee",
        "decline_dates": "employee",
        "propose_dates": "hr",
    }

    def check_completion(self, request) -> None:
        if request.available_budget is not None and request.dates_confirmed is True:
            request.status = "checked"

    def set_budget(self, request, data: dict) -> None:
        budget = data.get("available_budget")

        if request.available_budget is not None:
            raise ActionError(
                422, "budget_already_set", "Бюджет уже указан"
            )

        if budget is None or budget < 0:
            raise ActionError(
                422, "invalid_budget", "Некорректный бюджет"
            )

        request.available_budget = budget
        self.check_completion(request)

    def confirm_dates(self, request, data: dict) -> None:
        if request.dates_confirmed is not None:
            raise ActionError(
                422, "dates_already_reviewed", "Ответ по датам уже получен"
            )

        request.dates_confirmed = True
        self.check_completion(request)

    def decline_dates(self, request, data: dict) -> None:
        if request.dates_confirmed is not None:
            raise ActionError(
                422, "dates_already_reviewed", "Ответ по датам уже получен"
            )

        request.dates_confirmed = False

    def propose_dates(self, request, data: dict) -> None:
        if request.dates_confirmed is not False:
            raise ActionError(
                422, "dates_not_declined", "Даты не были отклонены"
            )

        set_dates(request, data)

class Checked(State):
    actions: ClassVar[dict[str, str]] = {
        "send_request": "system",
        "reject": "system",
    }

    def send_request(self, request, data: dict) -> None:
        if request.course_cost > request.available_budget:
            raise ActionError(
                422, "insufficient_budget", "Недостаточно бюджета"
            )

        request.status = "awaiting_response"

    def reject(self, request, data: dict) -> None:
        if request.course_cost <= request.available_budget:
            raise ActionError(
                422, "sufficient_budget", "Бюджета достаточно для обучения"
            )

        request.status = "rejected"

class AwaitingResponse(State):
    actions: ClassVar[dict[str, str]] = {
        "confirm_enrollment": "training_center",
        "reject": "training_center",
        "expire": "system",
    }

    def confirm_enrollment(self, request, data: dict) -> None:
        request.status = "enrolled"

    def reject(self, request, data: dict) -> None:
        request.status = "rejected"

    def expire(self, request, data: dict) -> None:
        request.status = "response_overdue"


class ResponseOverdue(State):
    actions: ClassVar[dict[str, str]] = {
        "retry": "hr",
        "cancel": "hr",
    }

    def retry(self, request, data: dict) -> None:
        request.status = "awaiting_response"

    def cancel(self, request, data: dict) -> None:
        request.status = "cancelled"

class Enrolled(State):
    pass


class Rejected(State):
    pass


class Cancelled(State):
    pass

STATES = {
    "draft": Draft,
    "on_review": OnReview,
    "on_approval": OnApproval,
    "checked": Checked,
    "awaiting_response": AwaitingResponse,
    "response_overdue": ResponseOverdue,
    "enrolled": Enrolled,
    "rejected": Rejected,
    "cancelled": Cancelled,
}