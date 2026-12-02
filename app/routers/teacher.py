from datetime import date

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse

from app.core.exceptions import BadRequest
from app.core.templating import render
from app.deps import require_teacher
from app.di import ApplicationInjector, get_injector
from app.models import Teacher
from app.schemas.course import AssignmentIn, CourseIn, GradeIn, MaterialIn, TestIn

router = APIRouter(prefix="/teacher", tags=["TeacherController"])


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise BadRequest("Некорректная дата дедлайна") from exc


# ---------- создание / редактирование курса ----------
@router.get("/courses/new")
async def new_course_form(
    request: Request, teacher: Teacher = Depends(require_teacher)
):
    return render(request, "teacher_course_form.html", user=teacher, active="courses", course=None)


@router.post("/courses/new")
async def create_course(
    title: str = Form(...),
    description: str = Form(""),
    category: str = Form(""),
    is_published: bool = Form(False),
    teacher: Teacher = Depends(require_teacher),
    injector: ApplicationInjector = Depends(get_injector),
):
    data = CourseIn(title=title, description=description, category=category, is_published=is_published)
    course = await injector.course_service.create_course(teacher, data)
    return RedirectResponse(f"/teacher/courses/{course.id}/edit?msg=Курс+создан", status_code=303)


@router.get("/courses/{course_id}/edit")
async def edit_course(
    request: Request,
    course_id: int,
    teacher: Teacher = Depends(require_teacher),
    injector: ApplicationInjector = Depends(get_injector),
):
    course, materials, assessments, titles = await injector.course_service.teacher_structure(
        teacher, course_id
    )
    return render(
        request,
        "teacher_course_edit.html",
        user=teacher,
        active="courses",
        course=course,
        materials=materials,
        assessments=assessments,
        module_titles=titles,
    )


@router.post("/courses/{course_id}/edit")
async def update_course(
    course_id: int,
    title: str = Form(...),
    description: str = Form(""),
    category: str = Form(""),
    is_published: bool = Form(False),
    teacher: Teacher = Depends(require_teacher),
    injector: ApplicationInjector = Depends(get_injector),
):
    data = CourseIn(title=title, description=description, category=category, is_published=is_published)
    await injector.course_service.update_course(teacher, course_id, data)
    return RedirectResponse(f"/teacher/courses/{course_id}/edit?msg=Изменения+сохранены", status_code=303)


# ---------- наполнение курса ----------
@router.post("/courses/{course_id}/materials")
async def add_material(
    course_id: int,
    module_number: int = Form(...),
    module_title: str = Form(""),
    title: str = Form(...),
    kind: str = Form("text"),
    duration_minutes: int = Form(15),
    content: str = Form(""),
    order_index: int = Form(0),
    teacher: Teacher = Depends(require_teacher),
    injector: ApplicationInjector = Depends(get_injector),
):
    data = MaterialIn(
        module_number=module_number, module_title=module_title, title=title, kind=kind,
        duration_minutes=duration_minutes, content=content, order_index=order_index,
    )
    await injector.course_service.add_material(teacher, course_id, data)
    return RedirectResponse(f"/teacher/courses/{course_id}/edit?msg=Материал+добавлен", status_code=303)


@router.post("/courses/{course_id}/assignments")
async def add_assignment(
    course_id: int,
    module_number: int = Form(...),
    title: str = Form(...),
    description: str = Form(""),
    deadline: str = Form(""),
    max_score: float = Form(100),
    teacher: Teacher = Depends(require_teacher),
    injector: ApplicationInjector = Depends(get_injector),
):
    data = AssignmentIn(
        module_number=module_number, title=title, description=description,
        deadline=_parse_date(deadline), max_score=max_score,
    )
    await injector.assignment_service.create(teacher, course_id, data)
    return RedirectResponse(f"/teacher/courses/{course_id}/edit?msg=Задание+добавлено", status_code=303)


@router.post("/courses/{course_id}/tests")
async def add_test(
    course_id: int,
    module_number: int = Form(...),
    title: str = Form(...),
    description: str = Form(""),
    deadline: str = Form(""),
    duration_minutes: int = Form(20),
    questions_json: str = Form("[]"),
    teacher: Teacher = Depends(require_teacher),
    injector: ApplicationInjector = Depends(get_injector),
):
    questions = injector.test_service.parse_questions(questions_json)
    data = TestIn(
        module_number=module_number, title=title, description=description,
        deadline=_parse_date(deadline), duration_minutes=duration_minutes, questions=questions,
    )
    await injector.test_service.create(teacher, course_id, data)
    return RedirectResponse(f"/teacher/courses/{course_id}/edit?msg=Тест+добавлен", status_code=303)


# ---------- проверка работ ----------
@router.get("/review")
async def review_list(
    request: Request,
    teacher: Teacher = Depends(require_teacher),
    injector: ApplicationInjector = Depends(get_injector),
):
    submissions = await injector.assignment_service.pending_for_teacher(teacher)
    return render(
        request, "teacher_review.html", user=teacher, active="review", submissions=submissions
    )


@router.post("/submissions/{submission_id}/grade")
async def grade_submission(
    submission_id: int,
    score: float = Form(...),
    teacher_comment: str = Form(""),
    teacher: Teacher = Depends(require_teacher),
    injector: ApplicationInjector = Depends(get_injector),
):
    await injector.assignment_service.review(
        teacher, submission_id, GradeIn(score=score, teacher_comment=teacher_comment)
    )
    return RedirectResponse("/teacher/review?msg=Оценка+выставлена", status_code=303)


# ---------- результаты обучающихся ----------
@router.get("/courses/{course_id}/results")
async def gradebook(
    request: Request,
    course_id: int,
    teacher: Teacher = Depends(require_teacher),
    injector: ApplicationInjector = Depends(get_injector),
):
    course, rows = await injector.result_service.gradebook(teacher, course_id)
    return render(
        request, "teacher_gradebook.html", user=teacher, active="courses", course=course, rows=rows
    )