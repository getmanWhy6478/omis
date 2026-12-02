from fastapi import APIRouter, Depends, Request

from app.core.templating import render
from app.deps import get_current_user
from app.di import ApplicationInjector, get_injector
from app.models import Student, Teacher, User

router = APIRouter(tags=["ProfileController"])


@router.get("/profile")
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