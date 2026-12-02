from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse

from app.core.exceptions import NotFound
from app.core.templating import render
from app.deps import require_student
from app.di import ApplicationInjector, get_injector
from app.models import Student, Test
from app.schemas.course import SubmissionIn


class AssessmentController:
    """Контроллер заданий и тестов."""

    router = APIRouter(prefix="/assessments", tags=["AssessmentController"])

    @staticmethod
    @router.get("/{assessment_id}")
    async def get_assessment(
        request: Request,
        assessment_id: int,
        retake: bool = False,
        student: Student = Depends(require_student),
        injector: ApplicationInjector = Depends(get_injector),
    ):
        assessment = await injector.assessment_repository.get(assessment_id)
        if assessment is None:
            raise NotFound("Оценивание не найдено")
        enrollment = await injector.access_control_service.require_enrollment(student, assessment.course_id)
        statuses = await injector.course_service.item_statuses(assessment.course_id, enrollment)
        status = statuses.get((assessment.type, assessment.id), "locked")
        latest = await injector.submission_repository.latest(enrollment.id, assessment.id)

        if isinstance(assessment, Test):
            test, _ = await injector.test_service.get_test(student, assessment.id)
            if retake or not (latest and latest.result):
                return render(
                    request, "test_take.html",
                    user=student, active="courses",
                    assessment=assessment, test=test, status=status,
                    course_title=assessment.course.title,
                    is_retake=retake,
                )
            return render(
                request, "assessment.html",
                user=student, active="courses",
                assessment=assessment, test=test, status=status,
                submission=latest, result=latest.result,
                course_title=assessment.course.title,
            )

        return render(
            request, "assessment.html",
            user=student, active="courses",
            assessment=assessment, test=None, status=status,
            submission=latest, result=latest.result if latest else None,
            course_title=assessment.course.title,
        )

    @staticmethod
    @router.post("/{assessment_id}/submit")
    async def submit_assignment(
        assessment_id: int,
        content: str = Form(""),
        student: Student = Depends(require_student),
        injector: ApplicationInjector = Depends(get_injector),
    ):
        await injector.assignment_service.submit(student, assessment_id, SubmissionIn(content=content))
        return RedirectResponse(
            f"/assessments/{assessment_id}?msg=Работа+отправлена+на+проверку", status_code=303
        )

    @staticmethod
    @router.post("/{assessment_id}/submit-test")
    async def submit_test(
        request: Request,
        assessment_id: int,
        student: Student = Depends(require_student),
        injector: ApplicationInjector = Depends(get_injector),
    ):
        form = await request.form()
        answers: dict[int, int] = {}
        for key, value in form.items():
            if key.startswith("q_"):
                try:
                    answers[int(key[2:])] = int(value)
                except (TypeError, ValueError):
                    continue
        result = await injector.test_service.evaluate(student, assessment_id, answers)
        return RedirectResponse(
            f"/assessments/{assessment_id}?msg=Тест+проверен:+{result.score:g}+из+{result.max_score:g}",
            status_code=303,
        )