from datetime import datetime, timezone

from app.core.exceptions import BadRequest, Forbidden, NotFound
from app.models import AssessmentResult, Assignment, Student, Submission, Teacher
from app.repositories.assessment_repository import AssessmentRepository, SubmissionRepository
from app.repositories.result_repository import ResultRepository
from app.schemas.course import AssignmentIn, GradeIn, SubmissionIn
from app.services.access_control_service import AccessControlService


class AssignmentService:
    def __init__(
        self,
        assessments: AssessmentRepository,
        submissions: SubmissionRepository,
        results: ResultRepository,
        access: AccessControlService,
    ):
        self.assessments = assessments
        self.submissions = submissions
        self.results = results
        self.access = access

    async def create(self, teacher: Teacher, course_id: int, data: AssignmentIn) -> Assignment:
        await self.access.require_owner(teacher, course_id)
        assignment = Assignment(course_id=course_id, type="assignment", **data.model_dump())
        return await self.assessments.add(assignment)

    async def submit(self, student: Student, assessment_id: int, data: SubmissionIn) -> Submission:
        assessment = await self.assessments.get(assessment_id)
        if assessment is None or not isinstance(assessment, Assignment):
            raise NotFound("Задание не найдено")
        enrollment = await self.access.require_enrollment(student, assessment.course_id)

        submission = await self.submissions.add(
            Submission(
                assessment_id=assessment.id, enrollment_id=enrollment.id, content=data.content.strip()
            )
        )
        await self.results.add(
            AssessmentResult(
                submission_id=submission.id,
                enrollment_id=enrollment.id,
                assessment_id=assessment.id,
                score=0,
                max_score=assessment.max_score,
                status="pending",
            )
        )
        return submission

    async def review(self, teacher: Teacher, submission_id: int, data: GradeIn) -> AssessmentResult:
        submission = await self.submissions.get(submission_id)
        if submission is None or submission.result is None:
            raise NotFound("Работа не найдена")
        await self.access.require_owner(teacher, submission.assessment.course_id)
        if data.score > submission.assessment.max_score:
            raise BadRequest(f"Максимальный балл за работу: {submission.assessment.max_score:g}")

        result = submission.result
        result.score = data.score
        result.max_score = submission.assessment.max_score
        result.teacher_comment = data.teacher_comment.strip()
        result.status = "graded"
        result.graded_at = datetime.now(timezone.utc)
        return result

    async def pending_for_teacher(self, teacher: Teacher) -> list[Submission]:
        return await self.submissions.list_pending_for_teacher(teacher.id)