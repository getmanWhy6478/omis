from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.database import init_db
from app.core.exceptions import AppError, NotAuthenticated
from app.core.templating import render
from app.routers import assessments, auth, courses, dashboard, materials, results, teacher, profile


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()  # dev-режим; в продакшене: alembic upgrade head
    yield


app = FastAPI(title=settings.APP_NAME, lifespan=lifespan, docs_url="/docs")
app.mount("/static", StaticFiles(directory=str(settings.STATIC_DIR)), name="static")

for module in (auth, dashboard, courses, materials, assessments, results, teacher, profile):
    app.include_router(module.router)


@app.exception_handler(NotAuthenticated)
async def not_authenticated_handler(request: Request, exc: NotAuthenticated):
    return RedirectResponse("/login", status_code=303)


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):
    return render(
        request, "error.html", status_code=exc.status_code,
        code=exc.status_code, message=exc.message,
    )