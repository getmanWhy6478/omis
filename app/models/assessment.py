from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Assessment(Base):
    """Абстрактное оценивание. Единая таблица + discriminator 'type'."""

    __tablename__ = "assessments"

    id: Mapped[int] = mapped_column(primary_key=True)
    type: Mapped[str] = mapped_column(String(20))
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    module_number: Mapped[int] = mapped_column(Integer, default=1)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    deadline: Mapped[date | None] = mapped_column(Date, nullable=True)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=0)
    max_score: Mapped[float] = mapped_column(Float, default=100.0)

    course: Mapped["Course"] = relationship(back_populates="assessments")
    submissions: Mapped[list["Submission"]] = relationship(
        back_populates="assessment", cascade="all, delete-orphan"
    )
    results: Mapped[list["AssessmentResult"]] = relationship(
        back_populates="assessment", cascade="all, delete-orphan"
    )

    __mapper_args__ = {"polymorphic_on": "type", "polymorphic_identity": "assessment"}

    @property
    def is_test(self) -> bool:
        return self.type == "test"

    @property
    def type_label(self) -> str:
        return "Тест" if self.is_test else "Задание"

    @property
    def icon(self) -> str:
        return "❓" if self.is_test else "📝"


class Assignment(Assessment):
    """Задание с ручной проверкой преподавателем."""

    __mapper_args__ = {"polymorphic_identity": "assignment"}


class Test(Assessment):
    """Тест с автоматической проверкой."""

    __mapper_args__ = {"polymorphic_identity": "test"}

    questions: Mapped[list["Question"]] = relationship(
        back_populates="assessment",
        cascade="all, delete-orphan",
        order_by="Question.order_index",
        lazy="selectin",
    )

    @property
    def questions_count(self) -> int:
        return len(self.questions)


class Question(Base):
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(primary_key=True)
    assessment_id: Mapped[int] = mapped_column(ForeignKey("assessments.id", ondelete="CASCADE"), index=True)
    text: Mapped[str] = mapped_column(Text)
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    score: Mapped[float] = mapped_column(Float, default=1.0)

    assessment: Mapped["Test"] = relationship(back_populates="questions")
    options: Mapped[list["AnswerOption"]] = relationship(
        back_populates="question", cascade="all, delete-orphan", order_by="AnswerOption.order_index", lazy="selectin"
    )


class AnswerOption(Base):
    __tablename__ = "answer_options"

    id: Mapped[int] = mapped_column(primary_key=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"), index=True)
    text: Mapped[str] = mapped_column(String(500))
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False)
    order_index: Mapped[int] = mapped_column(Integer, default=0)

    question: Mapped["Question"] = relationship(back_populates="options")


class Submission(Base):
    """Попытка сдачи задания/теста."""

    __tablename__ = "submissions"

    id: Mapped[int] = mapped_column(primary_key=True)
    assessment_id: Mapped[int] = mapped_column(ForeignKey("assessments.id", ondelete="CASCADE"), index=True)
    enrollment_id: Mapped[int] = mapped_column(ForeignKey("enrollments.id", ondelete="CASCADE"), index=True)
    content: Mapped[str] = mapped_column(Text, default="")
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    assessment: Mapped["Assessment"] = relationship(back_populates="submissions", lazy="selectin")
    enrollment: Mapped["Enrollment"] = relationship(back_populates="submissions", lazy="selectin")
    responses: Mapped[list["QuestionResponse"]] = relationship(
        back_populates="submission", cascade="all, delete-orphan", lazy="selectin"
    )
    result: Mapped["AssessmentResult | None"] = relationship(
        back_populates="submission", cascade="all, delete-orphan", uselist=False, lazy="selectin"
    )


class QuestionResponse(Base):
    __tablename__ = "question_responses"

    id: Mapped[int] = mapped_column(primary_key=True)
    submission_id: Mapped[int] = mapped_column(ForeignKey("submissions.id", ondelete="CASCADE"), index=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"))
    selected_option_id: Mapped[int] = mapped_column(ForeignKey("answer_options.id", ondelete="CASCADE"))

    submission: Mapped["Submission"] = relationship(back_populates="responses")
    question: Mapped["Question"] = relationship(lazy="selectin")
    selected_option: Mapped["AnswerOption"] = relationship(lazy="selectin")


class AssessmentResult(Base):
    __tablename__ = "assessment_results"

    id: Mapped[int] = mapped_column(primary_key=True)
    submission_id: Mapped[int] = mapped_column(
        ForeignKey("submissions.id", ondelete="CASCADE"), unique=True
    )
    enrollment_id: Mapped[int] = mapped_column(ForeignKey("enrollments.id", ondelete="CASCADE"), index=True)
    assessment_id: Mapped[int] = mapped_column(ForeignKey("assessments.id", ondelete="CASCADE"), index=True)
    score: Mapped[float] = mapped_column(Float, default=0.0)
    max_score: Mapped[float] = mapped_column(Float, default=100.0)
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending | graded
    teacher_comment: Mapped[str] = mapped_column(Text, default="")
    graded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    submission: Mapped["Submission"] = relationship(back_populates="result", lazy="selectin")
    enrollment: Mapped["Enrollment"] = relationship(back_populates="results", lazy="selectin")
    assessment: Mapped["Assessment"] = relationship(back_populates="results", lazy="selectin")

    @property
    def percent(self) -> int:
        return int(round(self.score / self.max_score * 100)) if self.max_score else 0

    @property
    def status_label(self) -> str:
        return "Оценено" if self.status == "graded" else "На проверке"


from app.models.course import Course, Enrollment  # noqa: E402,F401