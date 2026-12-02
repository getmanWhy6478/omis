from fastapi import APIRouter, Depends, Request

from app.core.templating import render
from app.deps import require_student
from app.di import ApplicationInjector, get_injector
from app.models import Student

router = APIRouter(tags=["ResultController"])


@router.get("/results")
async def show_results(
    request: Request,
    student: Student = Depends(require_student),
    injector: ApplicationInjector = Depends(get_injector),
):
    rows, average = await injector.result_service.student_results(student)
    return render(
        request, "results.html", user=student, active="results", rows=rows, average=average
    )