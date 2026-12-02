from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.repositories.assessment_repository import (
    AnswerOptionRepository,
    AssessmentRepository,
    QuestionRepository,
    QuestionResponseRepository,
    SubmissionRepository,
)
from app.repositories.course_repository import CourseRepository, EnrollmentRepository
from app.repositories.material_repository import MaterialRepository
from app.repositories.result_repository import ResultRepository
from app.repositories.user_repository import UserRepository
from app.services.access_control_service import AccessControlService
from app.services.assignment_service import AssignmentService
from app.services.auth_service import AuthService
from app.services.course_service import CourseService
from app.services.dashboard_service import DashboardService
from app.services.material_service import MaterialService
from app.services.result_service import ResultService
from app.services.test_service import TestService


class ApplicationInjector:
    """DI-контейнер: репозитории → сервисы → контроллеры → UI."""

    def __init__(self, session: AsyncSession):
        self.session = session

        # --- репозитории ---
        self.user_repository = UserRepository(session)
        self.course_repository = CourseRepository(session)
        self.enrollment_repository = EnrollmentRepository(session)
        self.material_repository = MaterialRepository(session)
        self.assessment_repository = AssessmentRepository(session)
        self.question_repository = QuestionRepository(session)
        self.answer_option_repository = AnswerOptionRepository(session)
        self.submission_repository = SubmissionRepository(session)
        self.question_response_repository = QuestionResponseRepository(session)
        self.result_repository = ResultRepository(session)

        # --- сервисы ---
        self.auth_service = AuthService(self.user_repository)
        self.access_control_service = AccessControlService(
            self.course_repository, self.enrollment_repository
        )
        self.course_service = CourseService(
            self.course_repository,
            self.enrollment_repository,
            self.material_repository,
            self.assessment_repository,
            self.result_repository,
            self.access_control_service,
        )
        self.material_service = MaterialService(
            self.material_repository, self.access_control_service, self.course_service
        )
        self.assignment_service = AssignmentService(
            self.assessment_repository,
            self.submission_repository,
            self.result_repository,
            self.access_control_service,
        )
        self.test_service = TestService(
            self.assessment_repository,
            self.question_repository,
            self.answer_option_repository,
            self.submission_repository,
            self.question_response_repository,
            self.result_repository,
            self.access_control_service,
        )
        self.result_service = ResultService(
            self.result_repository,
            self.enrollment_repository,
            self.access_control_service,
            self.course_service,
        )
        self.dashboard_service = DashboardService(
            self.course_service,
            self.course_repository,
            self.enrollment_repository,
            self.result_repository,
        )

        # --- контроллеры ---
        from app.controllers.auth_controller import AuthController
        from app.controllers.course_controller import CourseController
        from app.controllers.content_controller import ContentController
        from app.controllers.assessment_controller import AssessmentController
        from app.controllers.result_controller import ResultController

        self.auth_controller = AuthController
        self.course_controller = CourseController
        self.content_controller = ContentController
        self.assessment_controller = AssessmentController
        self.result_controller = ResultController

        # --- UI ---
        from app.ui.learning_platform_ui import LearningPlatformUI
        self.ui = LearningPlatformUI


def get_injector(session: AsyncSession = Depends(get_db)) -> ApplicationInjector:
    return ApplicationInjector(session)