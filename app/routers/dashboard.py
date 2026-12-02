from fastapi import APIRouter, Depends, Request

from app.deps import get_current_user
from app.di import ApplicationInjector, get_injector
from app.models import Student, User
from app.core.templating import render

router = APIRouter(tags=["UIController"])


@router.get("/")
async def show_dashboard(
    request: Request,
    user: User = Depends(get_current_user),
    injector: ApplicationInjector = Depends(get_injector),
):
    dashboard = injector.dashboard_service
    if isinstance(user, Student):
        return render(
            request,
            "dashboard.html",
            user=user,
            active="dashboard",
            stats=await dashboard.student_stats(user),
            courses=await dashboard.continue_learning(user),
        )
    return render(
        request,
        "teacher_dashboard.html",
        user=user,
        active="dashboard",
        stats=await dashboard.teacher_stats(user),
        courses=await dashboard.teacher_courses(user),
    )