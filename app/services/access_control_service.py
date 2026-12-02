from app.core.exceptions import Forbidden, NotFound
from app.models import Course, Enrollment, Student, Teacher
from app.repositories.course_repository import CourseRepository, EnrollmentRepository


class AccessControlService:
    def __init__(self, courses: CourseRepository, enrollments: EnrollmentRepository):
        self.courses = courses
        self.enrollments = enrollments

    async def require_course(self, course_id: int) -> Course:
        course = await self.courses.get(course_id)
        if course is None:
            raise NotFound("Курс не найден")
        return course

    async def require_enrollment(self, student: Student, course_id: int) -> Enrollment:
        await self.require_course(course_id)
        enrollment = await self.enrollments.get(student.id, course_id)
        if enrollment is None:
            raise Forbidden("Вы не записаны на этот курс")
        return enrollment

    async def require_owner(self, teacher: Teacher, course_id: int) -> Course:
        course = await self.require_course(course_id)
        if course.teacher_id != teacher.id:
            raise Forbidden("Это курс другого преподавателя")
        return course