from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse

from app.core.config import settings
from app.core.exceptions import AppError, BadRequest
from app.core.templating import render
from app.di import ApplicationInjector, get_injector
from app.schemas.auth import LoginRequest, RegisterRequest

router = APIRouter(tags=["AuthController"])


@router.get("/login")
async def show_login(request: Request):
    return render(
        request, "login.html",
        error=request.query_params.get("error"),
        success=request.query_params.get("success"),
        login_value="",
    )


@router.post("/login")
async def process_login(
    request: Request,
    login: str = Form(""),
    password: str = Form(""),
    injector: ApplicationInjector = Depends(get_injector),
):
    try:
        data = LoginRequest(login=login, password=password)
    except ValueError:
        return render(
            request, "login.html",
            error="Введите логин и пароль",
            login_value=login, status_code=400,
        )

    user = await injector.auth_service.authenticate(data)
    if user is None:
        return render(
            request, "login.html",
            error="Неверный логин или пароль",
            login_value=login, status_code=401,
        )

    response = RedirectResponse("/", status_code=303)
    response.set_cookie(
        settings.COOKIE_NAME,
        injector.auth_service.issue_token(user),
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        httponly=True, samesite="lax", secure=settings.COOKIE_SECURE,
    )
    return response


@router.get("/register")
async def show_register(request: Request):
    return render(
        request, "register.html",
        error=None, values={"login": "", "first_name": "", "last_name": ""},
    )


@router.post("/register")
async def process_register(
    request: Request,
    login: str = Form(""),
    first_name: str = Form(""),
    last_name: str = Form(""),
    password: str = Form(""),
    password_confirm: str = Form(""),
    injector: ApplicationInjector = Depends(get_injector),
):
    values = {
        "login": login,
        "first_name": first_name,
        "last_name": last_name,
    }
    try:
        data = RegisterRequest(
            login=login, first_name=first_name, last_name=last_name,
            password=password, password_confirm=password_confirm,
        )
    except ValueError as exc:
        return render(
            request, "register.html",
            error=_first_error(exc), values=values, status_code=400,
        )

    try:
        await injector.auth_service.register(data)
    except BadRequest as exc:
        return render(
            request, "register.html",
            error=exc.message, values=values, status_code=400,
        )

    return RedirectResponse(
        "/login?success=Регистрация+прошла+успешно.+Войдите+в+систему.",
        status_code=303,
    )


@router.get("/logout")
async def logout():
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie(settings.COOKIE_NAME)
    return response


def _first_error(exc: Exception) -> str:
    """Извлекаем первое понятное сообщение из ошибки Pydantic."""
    try:
        import json
        payload = json.loads(str(exc))
        if isinstance(payload, list) and payload:
            return payload[0].get("msg", "Некорректные данные")
    except Exception:
        pass
    return str(exc) or "Некорректные данные"