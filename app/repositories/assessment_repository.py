from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload, with_polymorphic

from app.models import (
    AnswerOption,
    Assessment,
    AssessmentResult,
    Course,
    Question,
    QuestionResponse,
    Submission,
    Test,
)


class AssessmentRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, assessment_id: int) -> Assessment | None:
        return await self.session.get(Assessment, assessment_id)

    async def list_by_course(self, course_id: int, type_: str | None = None) -> list[Assessment]:
        # Используем with_polymorphic, чтобы SQLAlchemy знал о подклассе Test
        # и мог применить к нему selectinload
        poly = with_polymorphic(Assessment, [Test])
        stmt = select(poly).where(Assessment.course_id == course_id)
        if type_:
            stmt = stmt.where(Assessment.type == type_)

        # Явно загружаем вопросы для всех объектов типа Test в этом запросе
        stmt = stmt.options(selectinload(poly.Test.questions))
        stmt = stmt.order_by(Assessment.module_number, Assessment.id)

        return list((await self.session.execute(stmt)).scalars().all())

    async def add(self, assessment: Assessment) -> Assessment:
        self.session.add(assessment)
        await self.session.flush()
        return assessment


class QuestionRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def add(self, question: Question) -> Question:
        self.session.add(question)
        await self.session.flush()
        return question

    async def get_test(self, test_id: int) -> Test | None:
        stmt = (
            select(Test)
            .where(Test.id == test_id)
            .options(selectinload(Test.questions).selectinload(Question.options))
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()


class AnswerOptionRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def add_all(self, options: list[AnswerOption]) -> None:
        self.session.add_all(options)
        await self.session.flush()


class SubmissionRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def add(self, submission: Submission) -> Submission:
        self.session.add(submission)
        await self.session.flush()
        return submission

    async def get(self, submission_id: int) -> Submission | None:
        return await self.session.get(Submission, submission_id)

    async def latest(self, enrollment_id: int, assessment_id: int) -> Submission | None:
        stmt = (
            select(Submission)
            .where(
                Submission.enrollment_id == enrollment_id,
                Submission.assessment_id == assessment_id,
            )
            .order_by(Submission.id.desc())
            .limit(1)
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def list_pending_for_teacher(self, teacher_id: int) -> list[Submission]:
        stmt = (
            select(Submission)
            .join(Assessment, Assessment.id == Submission.assessment_id)
            .join(Course, Course.id == Assessment.course_id)
            .join(AssessmentResult, AssessmentResult.submission_id == Submission.id)
            .where(Course.teacher_id == teacher_id, AssessmentResult.status == "pending")
            .order_by(Submission.submitted_at)
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def count_pending_for_teacher(self, teacher_id: int) -> int:
        return len(await self.list_pending_for_teacher(teacher_id))


class QuestionResponseRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def add_all(self, responses: list[QuestionResponse]) -> None:
        self.session.add_all(responses)
        await self.session.flush()