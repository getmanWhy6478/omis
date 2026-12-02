from dataclasses import dataclass

from app.core.exceptions import Forbidden, NotFound
from app.models import Enrollment, Material, Student, Teacher, User
from app.repositories.material_repository import MaterialRepository
from app.services.access_control_service import AccessControlService
from app.services.course_service import CourseService


@dataclass
class MaterialView:
    material: Material
    course_id: int
    course_title: str
    status: str
    next_url: str | None
    can_complete: bool


class MaterialService:
    def __init__(
        self,
        materials: MaterialRepository,
        access: AccessControlService,
        courses: CourseService,
    ):
        self.materials = materials
        self.access = access
        self.courses = courses

    async def _enrollment(self, user: User, material: Material) -> Enrollment | None:
        if isinstance(user, Student):
            return await self.access.require_enrollment(user, material.course_id)
        await self.access.require_owner(user, material.course_id)
        return None

    async def open(self, user: User, material_id: int) -> MaterialView:
        material = await self.materials.get(material_id)
        if material is None:
            raise NotFound("Материал не найден")
        enrollment = await self._enrollment(user, material)

        statuses = await self.courses.item_statuses(material.course_id, enrollment)
        status = statuses.get(("material", material.id), "locked")
        if isinstance(user, Student) and status == "locked":
            raise Forbidden("Материал заблокирован: завершите предыдущие элементы курса")

        next_url = await self._next_url(material.course_id, material.id, enrollment)
        return MaterialView(
            material=material,
            course_id=material.course_id,
            course_title=material.course.title if material.course else "",
            status=status,
            next_url=next_url,
            can_complete=isinstance(user, Student) and status != "done",
        )

    async def complete(self, student: Student, material_id: int) -> str:
        material = await self.materials.get(material_id)
        if material is None:
            raise NotFound("Материал не найден")
        enrollment = await self.access.require_enrollment(student, material.course_id)
        statuses = await self.courses.item_statuses(material.course_id, enrollment)
        if statuses.get(("material", material.id)) == "locked":
            raise Forbidden("Материал ещё недоступен")

        await self.materials.mark_done(enrollment.id, material.id)
        statuses = await self.courses.item_statuses(material.course_id, enrollment)
        return await self._next_url(material.course_id, material.id, enrollment) or (
            f"/courses/{material.course_id}?msg=Материал+отмечен+как+изученный"
        )

    async def _next_url(self, course_id: int, material_id: int, enrollment: Enrollment | None) -> str | None:
        sequence, _ = await self.courses._sequence(course_id)
        statuses = await self.courses.item_statuses(course_id, enrollment)
        for index, entry in enumerate(sequence):
            if entry["kind"] == "material" and entry["obj"].id == material_id:
                for nxt in sequence[index + 1:]:
                    key = (nxt["kind"], nxt["obj"].id)
                    if statuses.get(key) != "locked":
                        obj = nxt["obj"]
                        return f"/materials/{obj.id}" if nxt["kind"] == "material" else f"/assessments/{obj.id}"
                return None
        return None