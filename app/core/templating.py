from datetime import date, datetime

from fastapi import Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.core.config import settings

templates = Jinja2Templates(directory=str(settings.TEMPLATES_DIR))

_MONTHS = (
    "января", "февраля", "марта", "апреля", "мая", "июня",
    "июля", "августа", "сентября", "октября", "ноября", "декабря",
)


def ru_date(value: date | datetime | None) -> str:
    if value is None:
        return "—"
    return f"{value.day} {_MONTHS[value.month - 1]}"


def ru_datetime(value: datetime | None) -> str:
    if value is None:
        return "—"
    return f"{value.day:02d}.{value.month:02d}.{value.year} {value:%H:%M}"

def ru_date_full(value: date | datetime | None) -> str:
    if value is None:
        return "—"
    return f"{value.day:02d}.{value.month:02d}.{value.year}"


templates.env.filters["ru_date_full"] = ru_date_full


templates.env.filters["ru_date"] = ru_date
templates.env.filters["ru_datetime"] = ru_datetime
templates.env.globals["app_name"] = settings.APP_NAME


def render(
    request: Request,
    template: str,
    *,
    user=None,
    active: str = "",
    status_code: int = 200,
    **context,
) -> HTMLResponse:
    ctx = {"user": user, "active": active, "msg": request.query_params.get("msg"), **context}
    return templates.TemplateResponse(request, template, ctx, status_code=status_code)