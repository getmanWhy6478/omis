from fastapi import APIRouter, Depends, Request

from app.core.templating import render
from app.deps import require_student
from app.di import ApplicationInjector, get_injector
from app.models import Student


class ResultController:
    """Контроллер результатов обучения."""

    router = APIRouter(tags=["ResultController"])

    @staticmethod
    @router.get("/results")
    async def get_results(
        request: Request,
        student: Student = Depends(require_student),
        injector: ApplicationInjector = Depends(get_injector),
    ):
        rows, average = await injector.result_service.student_results(student)
        return render(
            request, "results.html", user=student, active="results", rows=rows, average=average
        )