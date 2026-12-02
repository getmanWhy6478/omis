from dataclasses import dataclass, field
from datetime import date

@dataclass
class CourseCard:
    id: int
    title: str
    description: str
    category: str
    teacher_name: str
    modules_count: int
    enrolled: bool = False
    progress: int = 0
    is_owner: bool = False


@dataclass
class CourseItem:
    kind: str          # material | assignment | test
    id: int
    title: str
    meta: str
    icon: str
    status: str        # done | current | locked | pending
    url: str


@dataclass
class CourseModule:
    number: int
    title: str
    items: list[CourseItem] = field(default_factory=list)


@dataclass
class CourseDetail:
    id: int
    title: str
    description: str
    teacher_name: str
    modules_count: int
    progress: int
    enrolled: bool
    modules: list[CourseModule] = field(default_factory=list)


@dataclass
class StudentStats:
    courses_in_progress: int
    upcoming_deadlines: int
    average_score: int


@dataclass
class TeacherStats:
    courses_count: int
    students_count: int
    pending_count: int


@dataclass
class ResultRow:
    assessment_id: int
    course_title: str
    assessment_title: str
    type: str          # 'assignment' | 'test'
    type_label: str    # 'Задание' | 'Тест'
    date: date | None  # дата оценки или сдачи
    score: float
    max_score: float
    percent: int
    status: str        # 'graded' | 'pending'
    status_label: str
    comment: str


@dataclass
class GradebookRow:
    student_name: str
    progress: int
    average: int
    results: list