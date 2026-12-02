from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.core.templating import render
from app.deps import get_current_user
from app.di import ApplicationInjector, get_injector
from app.models import Student, Teacher, User


class LearningPlatformUI:
    """Главный интерфейс платформы — агрегирует контроллеры и рендерит HTML-страницы."""

    router = APIRouter(tags=["LearningPlatformUI"])

    @staticmethod
    @router.get("/", response_class=HTMLResponse)
    async def show_dashboard(
        request: Request,
        user: User = Depends(get_current_user),
        injector: ApplicationInjector = Depends(get_injector),
    ):
        dashboard = injector.dashboard_service
        if isinstance(user, Student):
            return render(
                request, "dashboard.html",
                user=user, active="dashboard",
                stats=await dashboard.student_stats(user),
                courses=await dashboard.continue_learning(user),
            )
        return render(
            request, "teacher_dashboard.html",
            user=user, active="dashboard",
            stats=await dashboard.teacher_stats(user),
            courses=await dashboard.teacher_courses(user),
        )

    @staticmethod
    @router.get("/profile", response_class=HTMLResponse)
    async def show_profile(
        request: Request,
        user: User = Depends(get_current_user),
        injector: ApplicationInjector = Depends(get_injector),
    ):
        if isinstance(user, Student):
            stats = await injector.dashboard_service.student_stats(user)
            enrollments = await injector.enrollment_repository.list_for_student(user.id)
            return render(
                request, "profile.html",
                user=user, active="profile",
                stats=stats,
                enrollments_count=len(enrollments),
                average_score=stats.average_score,
            )
        elif isinstance(user, Teacher):
            stats = await injector.dashboard_service.teacher_stats(user)
            courses = await injector.course_repository.list_by_teacher(user.id)
            return render(
                request, "profile.html",
                user=user, active="profile",
                stats=stats,
                courses_count=len(courses),
                students_count=stats.students_count,
            )
        return render(request, "profile.html", user=user, active="profile")