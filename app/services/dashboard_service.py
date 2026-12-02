from datetime import date

from app.models import Student, Teacher
from app.repositories.course_repository import CourseRepository, EnrollmentRepository
from app.repositories.result_repository import ResultRepository
from app.schemas.view import CourseCard, StudentStats, TeacherStats
from app.services.course_service import CourseService


class DashboardService:
    """Агрегация данных для главного окна (LearningPlatformUI.showDashboard)."""

    def __init__(
        self,
        courses: CourseService,
        course_repo: CourseRepository,
        enrollments: EnrollmentRepository,
        results: ResultRepository,
    ):
        self.courses = courses
        self.course_repo = course_repo
        self.enrollments = enrollments
        self.results = results

    async def student_stats(self, student: Student) -> StudentStats:
        enrollments = await self.enrollments.list_for_student(student.id)
        in_progress = 0
        for enrollment in enrollments:
            if await self.courses.progress_percent(enrollment) < 100:
                in_progress += 1
        return StudentStats(
            courses_in_progress=in_progress,
            upcoming_deadlines=await self.results.upcoming_deadlines_count(student.id, date.today()),
            average_score=await self.results.average_percent_for_student(student.id),
        )

    async def continue_learning(self, student: Student, limit: int = 4) -> list[CourseCard]:
        cards: list[CourseCard] = []
        for enrollment in await self.enrollments.list_for_student(student.id):
            progress = await self.courses.progress_percent(enrollment)
            if progress >= 100:
                continue
            course = enrollment.course
            cards.append(
                CourseCard(
                    id=course.id,
                    title=course.title,
                    description=course.description,
                    category=course.category,
                    teacher_name=course.teacher.short_name,
                    modules_count=0,
                    enrolled=True,
                    progress=progress,
                )
            )
            if len(cards) >= limit:
                break
        return cards

    async def teacher_stats(self, teacher: Teacher) -> TeacherStats:
        from app.repositories.assessment_repository import SubmissionRepository

        courses = await self.course_repo.list_by_teacher(teacher.id)
        submissions = SubmissionRepository(self.course_repo.session)
        return TeacherStats(
            courses_count=len(courses),
            students_count=await self.course_repo.students_count(teacher.id),
            pending_count=await submissions.count_pending_for_teacher(teacher.id),
        )

    async def teacher_courses(self, teacher: Teacher) -> list[CourseCard]:
        cards = []
        for course in await self.course_repo.list_by_teacher(teacher.id):
            students = await self.enrollments.list_for_course(course.id)
            cards.append(
                CourseCard(
                    id=course.id,
                    title=course.title,
                    description=course.description,
                    category=course.category or "Без категории",
                    teacher_name=teacher.short_name,
                    modules_count=len(students),
                    enrolled=False,
                    is_owner=True,
                )
            )
        return cards