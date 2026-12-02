from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Course, Enrollment


class CourseRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_catalog(
        self, search: str | None = None, category: str | None = None, published_only: bool = True
    ) -> list[Course]:
        stmt = select(Course).order_by(Course.created_at.desc(), Course.id.desc())
        if published_only:
            stmt = stmt.where(Course.is_published.is_(True))
        if search:
            stmt = stmt.where(Course.title.ilike(f"%{search}%"))
        if category:
            stmt = stmt.where(Course.category == category)
        return list((await self.session.execute(stmt)).scalars().all())

    async def list_categories(self) -> list[str]:
        stmt = select(Course.category).where(Course.is_published.is_(True)).distinct().order_by(Course.category)
        return [c for c in (await self.session.execute(stmt)).scalars().all() if c]

    async def list_by_teacher(self, teacher_id: int) -> list[Course]:
        stmt = select(Course).where(Course.teacher_id == teacher_id).order_by(Course.id.desc())
        return list((await self.session.execute(stmt)).scalars().all())

    async def get(self, course_id: int) -> Course | None:
        return await self.session.get(Course, course_id)

    async def get_with_structure(self, course_id: int) -> Course | None:
        stmt = (
            select(Course)
            .where(Course.id == course_id)
            .options(selectinload(Course.materials), selectinload(Course.assessments))
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def add(self, course: Course) -> Course:
        self.session.add(course)
        await self.session.flush()
        return course

    async def students_count(self, teacher_id: int) -> int:
        stmt = (
            select(func.count(func.distinct(Enrollment.student_id)))
            .join(Course, Course.id == Enrollment.course_id)
            .where(Course.teacher_id == teacher_id)
        )
        return (await self.session.execute(stmt)).scalar() or 0


class EnrollmentRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, student_id: int, course_id: int) -> Enrollment | None:
        stmt = select(Enrollment).where(
            Enrollment.student_id == student_id, Enrollment.course_id == course_id
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def get_by_id(self, enrollment_id: int) -> Enrollment | None:
        return await self.session.get(Enrollment, enrollment_id)

    async def list_for_student(self, student_id: int) -> list[Enrollment]:
        stmt = (
            select(Enrollment)
            .where(Enrollment.student_id == student_id)
            .order_by(Enrollment.enrolled_at.desc(), Enrollment.id.desc())
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def list_for_course(self, course_id: int) -> list[Enrollment]:
        stmt = select(Enrollment).where(Enrollment.course_id == course_id).order_by(Enrollment.id)
        return list((await self.session.execute(stmt)).scalars().all())

    async def map_for_student(self, student_id: int) -> dict[int, Enrollment]:
        return {e.course_id: e for e in await self.list_for_student(student_id)}

    async def add(self, enrollment: Enrollment) -> Enrollment:
        self.session.add(enrollment)
        await self.session.flush()
        return enrollment