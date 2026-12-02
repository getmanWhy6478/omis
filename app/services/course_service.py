from app.core.exceptions import BadRequest, NotFound
from app.core.templating import ru_date
from app.models import Assessment, Course, Enrollment, Material, Student, Teacher, User
from app.repositories.assessment_repository import AssessmentRepository
from app.repositories.course_repository import CourseRepository, EnrollmentRepository
from app.repositories.material_repository import MaterialRepository
from app.repositories.result_repository import ResultRepository
from app.schemas.course import CourseIn, MaterialIn
from app.schemas.view import CourseCard, CourseDetail, CourseItem, CourseModule
from app.services.access_control_service import AccessControlService

STATUS_LABELS = {
    "done": "✓ Пройдено",
    "current": "В процессе",
    "locked": "🔒 Заблокировано",
    "pending": "На проверке",
}


class CourseService:
    """Подсистема управления курсами + структура курса и прогресс."""

    def __init__(
        self,
        courses: CourseRepository,
        enrollments: EnrollmentRepository,
        materials: MaterialRepository,
        assessments: AssessmentRepository,
        results: ResultRepository,
        access: AccessControlService,
    ):
        self.courses = courses
        self.enrollments = enrollments
        self.materials = materials
        self.assessments = assessments
        self.results = results
        self.access = access

    # ---------- каталог ----------
    async def catalog(self, user: User, search: str | None, category: str | None) -> list[CourseCard]:
        if isinstance(user, Teacher):
            courses = await self.courses.list_catalog(search, category, published_only=False)
            enrolled_map: dict[int, Enrollment] = {}
        else:
            courses = await self.courses.list_catalog(search, category)
            enrolled_map = await self.enrollments.map_for_student(user.id)

        cards: list[CourseCard] = []
        for course in courses:
            enrollment = enrolled_map.get(course.id)
            progress = await self.progress_percent(enrollment) if enrollment else 0
            cards.append(
                CourseCard(
                    id=course.id,
                    title=course.title,
                    description=course.description,
                    category=course.category or "Без категории",
                    teacher_name=course.teacher.short_name,
                    modules_count=len(await self.materials.module_numbers(course.id)),
                    enrolled=enrollment is not None,
                    progress=progress,
                    is_owner=isinstance(user, Teacher) and course.teacher_id == user.id,
                )
            )
        return cards

    async def categories(self) -> list[str]:
        return await self.courses.list_categories()

    # ---------- прогресс ----------
    async def progress_percent(self, enrollment: Enrollment | None) -> int:
        if enrollment is None:
            return 0
        materials = await self.materials.list_by_course(enrollment.course_id)
        assessments = await self.assessments.list_by_course(enrollment.course_id)
        total = len(materials) + len(assessments)
        if total == 0:
            return 0
        done_materials = await self.materials.done_ids(enrollment.id)
        submitted = await self.results.submitted_ids(enrollment.id)
        completed = len(done_materials) + len(submitted)
        return min(100, int(round(completed * 100 / total)))

    # ---------- структура курса ----------
    async def _sequence(self, course_id: int) -> tuple[list[dict], dict[int, str]]:
        """Единая упорядоченная последовательность элементов курса."""
        materials = await self.materials.list_by_course(course_id)
        assessments = await self.assessments.list_by_course(course_id)
        titles = await self.materials.module_titles(course_id)

        sequence: list[dict] = []
        for m in materials:
            sequence.append({"module": m.module_number, "rank": (0, m.order_index, m.id), "kind": "material", "obj": m})
        for a in assessments:
            sequence.append({"module": a.module_number, "rank": (1, 0, a.id), "kind": a.type, "obj": a})
        sequence.sort(key=lambda x: (x["module"], x["rank"]))
        return sequence, titles

    async def item_statuses(self, course_id: int, enrollment: Enrollment | None) -> dict[tuple[str, int], str]:
        """Вычисляет статусы: всё до первого незавершённого — done, он — current, далее locked."""
        sequence, _ = await self._sequence(course_id)
        done_materials = await self.materials.done_ids(enrollment.id) if enrollment else set()
        submitted = await self.results.submitted_ids(enrollment.id) if enrollment else set()
        pending = await self.results.pending_ids(enrollment.id) if enrollment else set()

        statuses: dict[tuple[str, int], str] = {}
        reached_gap = False
        for entry in sequence:
            obj = entry["obj"]
            key = (entry["kind"], obj.id)
            if entry["kind"] == "material":
                completed = obj.id in done_materials
            else:
                completed = obj.id in submitted

            if completed:
                statuses[key] = "pending" if entry["kind"] == "assignment" and obj.id in pending else "done"
            elif not reached_gap:
                statuses[key] = "current"
                reached_gap = True
            else:
                statuses[key] = "locked"
        return statuses

    async def course_detail(self, user: User, course_id: int, tab: str = "materials") -> CourseDetail:
        course = await self.access.require_course(course_id)
        enrollment = None
        if isinstance(user, Student):
            enrollment = await self.enrollments.get(user.id, course_id)
        elif course.teacher_id != user.id:
            raise NotFound("Курс не найден")

        sequence, titles = await self._sequence(course_id)
        statuses = await self.item_statuses(course_id, enrollment)
        allowed = {"materials": {"material"}, "assignments": {"assignment"}, "tests": {"test"}}.get(
            tab, {"material"}
        )

        modules: dict[int, CourseModule] = {}
        for entry in sequence:
            if entry["kind"] not in allowed:
                continue
            obj = entry["obj"]
            number = entry["module"]
            module = modules.setdefault(
                number, CourseModule(number=number, title=titles.get(number) or f"Тема {number}")
            )
            module.items.append(self._item_view(entry["kind"], obj, statuses[(entry["kind"], obj.id)]))

        return CourseDetail(
            id=course.id,
            title=course.title,
            description=course.description,
            teacher_name=course.teacher.short_name,
            modules_count=len(await self.materials.module_numbers(course_id)),
            progress=await self.progress_percent(enrollment),
            enrolled=enrollment is not None,
            modules=[modules[k] for k in sorted(modules)],
        )

    @staticmethod
    def _item_view(kind: str, obj, status: str) -> CourseItem:
        if kind == "material":
            meta, url = obj.meta, f"/materials/{obj.id}"
        else:
            deadline = f" · до {ru_date(obj.deadline)}" if obj.deadline else ""
            if kind == "test":
                # Безопасное получение количества вопросов без триггера ленивой загрузки
                q_count = len(obj.questions) if hasattr(obj, 'questions') else 0
                meta = f"{q_count} вопросов · {obj.duration_minutes} мин{deadline}"
            else:
                meta = f"Задание · {obj.max_score:g} баллов{deadline}"
            url = f"/assessments/{obj.id}"
        return CourseItem(
            kind=kind, id=obj.id, title=obj.title, meta=meta, icon=obj.icon, status=status, url=url
        )

    # ---------- операции преподавателя ----------
    async def create_course(self, teacher: Teacher, data: CourseIn) -> Course:
        course = Course(teacher_id=teacher.id, **data.model_dump())
        return await self.courses.add(course)

    async def update_course(self, teacher: Teacher, course_id: int, data: CourseIn) -> Course:
        course = await self.access.require_owner(teacher, course_id)
        for field, value in data.model_dump().items():
            setattr(course, field, value)
        return course

    async def add_material(self, teacher: Teacher, course_id: int, data: MaterialIn) -> Material:
        await self.access.require_owner(teacher, course_id)
        material = Material(course_id=course_id, **data.model_dump())
        return await self.materials.add(material)

    async def teacher_structure(self, teacher: Teacher, course_id: int) -> tuple[Course, list, list, dict]:
        course = await self.access.require_owner(teacher, course_id)
        materials = await self.materials.list_by_course(course_id)
        assessments = await self.assessments.list_by_course(course_id)
        titles = await self.materials.module_titles(course_id)
        return course, materials, assessments, titles

    # ---------- запись на курс ----------
    async def enroll(self, student: Student, course_id: int) -> Enrollment:
        course = await self.access.require_course(course_id)
        if not course.is_published:
            raise BadRequest("Курс недоступен для записи")
        existing = await self.enrollments.get(student.id, course_id)
        if existing:
            return existing
        return await self.enrollments.add(Enrollment(student_id=student.id, course_id=course_id))