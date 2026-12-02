from app.models import Student, Teacher
from app.repositories.course_repository import EnrollmentRepository
from app.repositories.result_repository import ResultRepository
from app.schemas.view import GradebookRow, ResultRow
from app.services.access_control_service import AccessControlService
from app.services.course_service import CourseService


class ResultService:
    def __init__(
        self,
        results: ResultRepository,
        enrollments: EnrollmentRepository,
        access: AccessControlService,
        courses: CourseService,
    ):
        self.results = results
        self.enrollments = enrollments
        self.access = access
        self.courses = courses

    async def student_results(self, student: Student) -> tuple[list[ResultRow], int]:
        rows: list[ResultRow] = []
        for r in await self.results.list_for_student(student.id):
            sub = r.submission
            if r.graded_at is not None:
                event_date = r.graded_at.date()
            elif sub is not None and sub.submitted_at is not None:
                event_date = sub.submitted_at.date()
            else:
                event_date = None
            rows.append(
                ResultRow(
                    assessment_id=r.assessment_id,
                    course_title=r.assessment.course.title,
                    assessment_title=r.assessment.title,
                    type=r.assessment.type,
                    type_label=r.assessment.type_label,
                    date=event_date,
                    score=r.score,
                    max_score=r.max_score,
                    percent=r.percent,
                    status=r.status,
                    status_label=r.status_label,
                    comment=r.teacher_comment,
                )
            )
        return rows, await self.results.average_percent_for_student(student.id)

    async def gradebook(self, teacher: Teacher, course_id: int) -> tuple[object, list[GradebookRow]]:
        course = await self.access.require_owner(teacher, course_id)
        all_results = await self.results.list_for_course(course_id)
        rows: list[GradebookRow] = []
        for enrollment in await self.enrollments.list_for_course(course_id):
            student_results = [r for r in all_results if r.enrollment_id == enrollment.id]
            graded = [r for r in student_results if r.status == "graded" and r.max_score]
            average = int(round(sum(r.percent for r in graded) / len(graded))) if graded else 0
            rows.append(
                GradebookRow(
                    student_name=enrollment.student.full_name,
                    progress=await self.courses.progress_percent(enrollment),
                    average=average,
                    results=student_results,
                )
            )
        return course, rows