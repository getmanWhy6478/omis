from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

KIND_LABELS = {"video": "Видео", "text": "Текст", "practice": "Практика", "document": "Документ"}
KIND_ICONS = {"video": "🎬", "text": "📄", "practice": "🛠", "document": "📎"}


class Material(Base):
    __tablename__ = "materials"

    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    module_number: Mapped[int] = mapped_column(Integer, default=1)
    module_title: Mapped[str] = mapped_column(String(200), default="")
    title: Mapped[str] = mapped_column(String(200))
    kind: Mapped[str] = mapped_column(String(20), default="text")
    duration_minutes: Mapped[int] = mapped_column(Integer, default=15)
    content: Mapped[str] = mapped_column(Text, default="")
    order_index: Mapped[int] = mapped_column(Integer, default=0)

    course: Mapped["Course"] = relationship(back_populates="materials")
    progress_records: Mapped[list["MaterialProgress"]] = relationship(
        back_populates="material", cascade="all, delete-orphan"
    )

    @property
    def kind_label(self) -> str:
        return KIND_LABELS.get(self.kind, "Материал")

    @property
    def icon(self) -> str:
        return KIND_ICONS.get(self.kind, "📄")

    @property
    def meta(self) -> str:
        return f"{self.kind_label} · {self.duration_minutes} мин"


class MaterialProgress(Base):
    """Факт изучения материала (наличие записи со status='done')."""

    __tablename__ = "material_progress"
    __table_args__ = (UniqueConstraint("enrollment_id", "material_id", name="uq_material_progress"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    enrollment_id: Mapped[int] = mapped_column(ForeignKey("enrollments.id", ondelete="CASCADE"), index=True)
    material_id: Mapped[int] = mapped_column(ForeignKey("materials.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(20), default="done")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    enrollment: Mapped["Enrollment"] = relationship(back_populates="material_progress")
    material: Mapped["Material"] = relationship(back_populates="progress_records", lazy="selectin")


from app.models.course import Course, Enrollment  # noqa: E402,F401