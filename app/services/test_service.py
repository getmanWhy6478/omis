from datetime import datetime, timezone

from pydantic import ValidationError

from app.core.exceptions import BadRequest, NotFound
from app.models import (
    AnswerOption,
    AssessmentResult,
    Question,
    QuestionResponse,
    Student,
    Submission,
    Teacher,
    Test,
)
from app.repositories.assessment_repository import (
    AnswerOptionRepository,
    AssessmentRepository,
    QuestionRepository,
    QuestionResponseRepository,
    SubmissionRepository,
)
from app.repositories.result_repository import ResultRepository
from app.schemas.course import TestIn
from app.services.access_control_service import AccessControlService


class TestService:
    def __init__(
        self,
        assessments: AssessmentRepository,
        questions: QuestionRepository,
        options: AnswerOptionRepository,
        submissions: SubmissionRepository,
        responses: QuestionResponseRepository,
        results: ResultRepository,
        access: AccessControlService,
    ):
        self.assessments = assessments
        self.questions = questions
        self.options = options
        self.submissions = submissions
        self.responses = responses
        self.results = results
        self.access = access

    async def create(self, teacher: Teacher, course_id: int, data: TestIn) -> Test:
        await self.access.require_owner(teacher, course_id)
        for question in data.questions:
            if not any(o.is_correct for o in question.options):
                raise BadRequest(f"В вопросе «{question.text[:40]}» не отмечен правильный ответ")

        total = sum(q.score for q in data.questions)
        test = Test(
            course_id=course_id,
            type="test",
            module_number=data.module_number,
            title=data.title,
            description=data.description,
            deadline=data.deadline,
            duration_minutes=data.duration_minutes,
            max_score=total,
        )
        await self.assessments.add(test)

        for q_index, q_dto in enumerate(data.questions, start=1):
            question = await self.questions.add(
                Question(assessment_id=test.id, text=q_dto.text, score=q_dto.score, order_index=q_index)
            )
            await self.options.add_all(
                [
                    AnswerOption(
                        question_id=question.id, text=o.text, is_correct=o.is_correct, order_index=o_index
                    )
                    for o_index, o in enumerate(q_dto.options, start=1)
                ]
            )
        return test

    @staticmethod
    def parse_questions(raw: str) -> list:
        import json

        from app.schemas.course import QuestionIn

        try:
            payload = json.loads(raw or "[]")
            return [QuestionIn.model_validate(item) for item in payload]
        except (ValueError, TypeError, ValidationError) as exc:
            raise BadRequest("Некорректно заполнены вопросы теста") from exc

    async def get_test(self, student: Student, test_id: int) -> tuple[Test, Submission | None]:
        test = await self.questions.get_test(test_id)
        if test is None:
            raise NotFound("Тест не найден")
        enrollment = await self.access.require_enrollment(student, test.course_id)
        latest = await self.submissions.latest(enrollment.id, test.id)
        return test, latest

    async def evaluate(self, student: Student, test_id: int, answers: dict[int, int]) -> AssessmentResult:
        """Автоматическая проверка теста."""
        test = await self.questions.get_test(test_id)
        if test is None:
            raise NotFound("Тест не найден")
        enrollment = await self.access.require_enrollment(student, test.course_id)
        if not test.questions:
            raise BadRequest("В тесте нет вопросов")

        score = 0.0
        responses: list[QuestionResponse] = []
        submission = await self.submissions.add(
            Submission(assessment_id=test.id, enrollment_id=enrollment.id, content="")
        )

        for question in test.questions:
            option_id = answers.get(question.id)
            valid_ids = {o.id for o in question.options}
            if option_id not in valid_ids:
                raise BadRequest("Ответьте на все вопросы теста")
            selected = next(o for o in question.options if o.id == option_id)
            if selected.is_correct:
                score += question.score
            responses.append(
                QuestionResponse(
                    submission_id=submission.id, question_id=question.id, selected_option_id=option_id
                )
            )

        await self.responses.add_all(responses)
        return await self.results.add(
            AssessmentResult(
                submission_id=submission.id,
                enrollment_id=enrollment.id,
                assessment_id=test.id,
                score=score,
                max_score=test.max_score,
                status="graded",
                graded_at=datetime.now(timezone.utc),
            )
        )