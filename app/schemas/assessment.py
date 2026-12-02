from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List


class AnswerOptionOut(BaseModel):
    id: int
    text: str

    class Config:
        from_attributes = True


class QuestionOut(BaseModel):
    id: int
    text: str
    points: float
    order_index: int
    options: List[AnswerOptionOut] = []

    class Config:
        from_attributes = True


class AssessmentOut(BaseModel):
    id: int
    course_id: int
    title: str
    type: str
    max_score: float
    deadline: Optional[datetime] = None

    class Config:
        from_attributes = True


class TestOut(AssessmentOut):
    time_limit_minutes: int
    questions: List[QuestionOut] = []


class SubmissionCreate(BaseModel):
    answers: List[dict]  # [{"question_id": 1, "option_id": 2}, ...]


class SubmissionOut(BaseModel):
    id: int
    assessment_id: int
    student_id: int
    submitted_at: datetime
    status: str

    class Config:
        from_attributes = True


class ResultOut(BaseModel):
    id: int
    submission_id: int
    score: Optional[float] = None
    status: str
    teacher_comment: Optional[str] = None
    graded_at: Optional[datetime] = None

    class Config:
        from_attributes = True