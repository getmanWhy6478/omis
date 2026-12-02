from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse

from app.core.templating import render
from app.deps import get_current_user, require_student
from app.di import ApplicationInjector, get_injector
from app.models import Student, User


class ContentController:
    """Контроллер учебных материалов."""

    router = APIRouter(prefix="/materials", tags=["ContentController"])

    @staticmethod
    @router.get("/{material_id}")
    async def get_materials(
        request: Request,
        material_id: int,
        user: User = Depends(get_current_user),
        injector: ApplicationInjector = Depends(get_injector),
    ):
        view = await injector.material_service.open(user, material_id)
        return render(
            request, "material.html", user=user, active="courses", view=view,
            course_title=view.material.course.title,
        )

    @staticmethod
    @router.post("/{material_id}/complete")
    async def complete_material(
        material_id: int,
        student: Student = Depends(require_student),
        injector: ApplicationInjector = Depends(get_injector),
    ):
        redirect_to = await injector.material_service.complete(student, material_id)
        return RedirectResponse(redirect_to, status_code=303)