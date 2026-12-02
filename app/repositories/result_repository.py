from datetime import date

from sqlalchemy import exists, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Assessment, AssessmentResult, Course, Enrollment, Submission


class ResultRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def add(self, result: AssessmentResult) -> AssessmentResult:
        self.session.add(result)
        await self.session.flush()
        return result

    async def list_for_student(self, student_id: int) -> list[AssessmentResult]:
        stmt = (
            select(AssessmentResult)
            .join(Enrollment, Enrollment.id == AssessmentResult.enrollment_id)
            .where(Enrollment.student_id == student_id)
            .options(
                selectinload(AssessmentResult.assessment).selectinload(Assessment.course),
                selectinload(AssessmentResult.submission),
            )
            .order_by(AssessmentResult.id.desc())
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def list_for_course(self, course_id: int) -> list[AssessmentResult]:
        stmt = (
            select(AssessmentResult)
            .join(Enrollment, Enrollment.id == AssessmentResult.enrollment_id)
            .where(Enrollment.course_id == course_id)
            .order_by(Enrollment.student_id, AssessmentResult.assessment_id)
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def average_percent_for_student(self, student_id: int) -> int:
        stmt = (
            select(func.avg(AssessmentResult.score * 100.0 / AssessmentResult.max_score))
            .join(Enrollment, Enrollment.id == AssessmentResult.enrollment_id)
            .where(
                Enrollment.student_id == student_id,
                AssessmentResult.status == "graded",
                AssessmentResult.max_score > 0,
            )
        )
        value = (await self.session.execute(stmt)).scalar()
        return int(round(value)) if value else 0

    async def submitted_ids(self, enrollment_id: int) -> set[int]:
        stmt = select(Submission.assessment_id).where(Submission.enrollment_id == enrollment_id)
        return set((await self.session.execute(stmt)).scalars().all())

    async def graded_ids(self, enrollment_id: int) -> set[int]:
        stmt = select(AssessmentResult.assessment_id).where(
            AssessmentResult.enrollment_id == enrollment_id, AssessmentResult.status == "graded"
        )
        return set((await self.session.execute(stmt)).scalars().all())

    async def pending_ids(self, enrollment_id: int) -> set[int]:
        stmt = select(AssessmentResult.assessment_id).where(
            AssessmentResult.enrollment_id == enrollment_id, AssessmentResult.status == "pending"
        )
        return set((await self.session.execute(stmt)).scalars().all())

    async def upcoming_deadlines_count(self, student_id: int, today: date) -> int:
        graded = exists(
            select(AssessmentResult.id).where(
                AssessmentResult.assessment_id == Assessment.id,
                AssessmentResult.enrollment_id == Enrollment.id,
                AssessmentResult.status == "graded",
            )
        )
        stmt = (
            select(func.count(func.distinct(Assessment.id)))
            .join(Enrollment, Enrollment.course_id == Assessment.course_id)
            .where(
                Enrollment.student_id == student_id,
                Assessment.deadline.is_not(None),
                Assessment.deadline >= today,
                ~graded,
            )
        )
        return (await self.session.execute(stmt)).scalar() or 0