from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import RedirectResponse

from app.core.templating import render
from app.deps import get_current_user, require_student
from app.di import ApplicationInjector, get_injector
from app.models import Student, Teacher, User


class CourseController:
    """Контроллер управления курсами."""

    router = APIRouter(prefix="/courses", tags=["CourseController"])

    @staticmethod
    @router.get("")
    async def list_courses(
        request: Request,
        search: str | None = Query(None),
        category: str | None = Query(None),
        user: User = Depends(get_current_user),
        injector: ApplicationInjector = Depends(get_injector),
    ):
        return render(
            request, "courses.html",
            user=user, active="courses",
            courses=await injector.course_service.catalog(user, search, category),
            categories=await injector.course_service.categories(),
            search=search or "",
            category=category or "",
        )

    @staticmethod
    @router.get("/{course_id}")
    async def show_course(
        request: Request,
        course_id: int,
        tab: str = Query("materials", pattern="^(materials|assignments|tests)$"),
        user: User = Depends(get_current_user),
        injector: ApplicationInjector = Depends(get_injector),
    ):
        if isinstance(user, Teacher):
            return RedirectResponse(f"/teacher/courses/{course_id}/edit", status_code=303)
        detail = await injector.course_service.course_detail(user, course_id, tab)
        return render(
            request, "course_detail.html", user=user, active="courses", course=detail, tab=tab
        )

    @staticmethod
    @router.post("/{course_id}/enroll")
    async def enroll(
        course_id: int,
        student: Student = Depends(require_student),
        injector: ApplicationInjector = Depends(get_injector),
    ):
        await injector.course_service.enroll(student, course_id)
        return RedirectResponse(f"/courses/{course_id}?msg=Вы+записаны+на+курс", status_code=303)