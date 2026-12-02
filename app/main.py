from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.database import init_db
from app.core.exceptions import AppError, NotAuthenticated
from app.core.templating import render
from app.controllers import auth_controller, course_controller, content_controller, assessment_controller, result_controller
from app.ui import learning_platform_ui
from app.routers import teacher


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title=settings.APP_NAME, lifespan=lifespan, docs_url="/docs")
app.mount("/static", StaticFiles(directory=str(settings.STATIC_DIR)), name="static")

# Контроллеры
app.include_router(auth_controller.AuthController.router)
app.include_router(course_controller.CourseController.router)
app.include_router(content_controller.ContentController.router)
app.include_router(assessment_controller.AssessmentController.router)
app.include_router(result_controller.ResultController.router)

# UI
app.include_router(learning_platform_ui.LearningPlatformUI.router)

app.include_router(teacher.router)


@app.exception_handler(NotAuthenticated)
async def not_authenticated_handler(request: Request, exc: NotAuthenticated):
    return RedirectResponse("/login", status_code=303)


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):
    return render(
        request, "error.html", status_code=exc.status_code,
        code=exc.status_code, message=exc.message,
    )