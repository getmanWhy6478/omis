from datetime import date

from pydantic import BaseModel, Field


class CourseIn(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = ""
    category: str = Field(default="", max_length=100)
    is_published: bool = True


class MaterialIn(BaseModel):
    module_number: int = Field(ge=1, le=100)
    module_title: str = Field(default="", max_length=200)
    title: str = Field(min_length=3, max_length=200)
    kind: str = Field(default="text", pattern="^(video|text|practice|document)$")
    duration_minutes: int = Field(default=15, ge=0, le=1000)
    content: str = ""
    order_index: int = Field(default=0, ge=0)


class AssignmentIn(BaseModel):
    module_number: int = Field(ge=1, le=100)
    title: str = Field(min_length=3, max_length=200)
    description: str = ""
    deadline: date | None = None
    max_score: float = Field(default=100.0, gt=0, le=1000)


class AnswerOptionIn(BaseModel):
    text: str = Field(min_length=1, max_length=500)
    is_correct: bool = False


class QuestionIn(BaseModel):
    text: str = Field(min_length=3)
    score: float = Field(default=1.0, gt=0, le=100)
    options: list[AnswerOptionIn] = Field(min_length=2)


class TestIn(BaseModel):
    module_number: int = Field(ge=1, le=100)
    title: str = Field(min_length=3, max_length=200)
    description: str = ""
    deadline: date | None = None
    duration_minutes: int = Field(default=20, ge=1, le=600)
    questions: list[QuestionIn] = Field(min_length=1)


class SubmissionIn(BaseModel):
    content: str = Field(min_length=1, max_length=20000)


class GradeIn(BaseModel):
    score: float = Field(ge=0)
    teacher_comment: str = Field(default="", max_length=5000)