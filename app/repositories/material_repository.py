from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Assessment, Material, MaterialProgress


class MaterialRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_by_course(self, course_id: int) -> list[Material]:
        stmt = (
            select(Material)
            .where(Material.course_id == course_id)
            .order_by(Material.module_number, Material.order_index, Material.id)
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def get(self, material_id: int) -> Material | None:
        return await self.session.get(Material, material_id)

    async def add(self, material: Material) -> Material:
        self.session.add(material)
        await self.session.flush()
        return material

    async def module_titles(self, course_id: int) -> dict[int, str]:
        stmt = select(Material.module_number, Material.module_title).where(Material.course_id == course_id)
        titles: dict[int, str] = {}
        for number, title in (await self.session.execute(stmt)).all():
            if title and number not in titles:
                titles[number] = title
        return titles

    async def module_numbers(self, course_id: int) -> set[int]:
        m = select(Material.module_number).where(Material.course_id == course_id)
        a = select(Assessment.module_number).where(Assessment.course_id == course_id)
        numbers = set((await self.session.execute(m)).scalars().all())
        numbers |= set((await self.session.execute(a)).scalars().all())
        return numbers

    async def done_ids(self, enrollment_id: int) -> set[int]:
        stmt = select(MaterialProgress.material_id).where(
            MaterialProgress.enrollment_id == enrollment_id, MaterialProgress.status == "done"
        )
        return set((await self.session.execute(stmt)).scalars().all())

    async def mark_done(self, enrollment_id: int, material_id: int) -> None:
        stmt = select(MaterialProgress).where(
            MaterialProgress.enrollment_id == enrollment_id,
            MaterialProgress.material_id == material_id,
        )
        record = (await self.session.execute(stmt)).scalar_one_or_none()
        if record is None:
            self.session.add(
                MaterialProgress(enrollment_id=enrollment_id, material_id=material_id, status="done")
            )
        else:
            record.status = "done"
        await self.session.flush()