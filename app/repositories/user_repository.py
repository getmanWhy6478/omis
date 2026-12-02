from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Student, Teacher, User


class UserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_login(self, login: str) -> User | None:
        for model in (Student, Teacher):
            found = await self.session.execute(select(model).where(model.login == login))
            user = found.scalar_one_or_none()
            if user is not None:
                return user
        return None

    async def login_exists(self, login: str) -> bool:
        return await self.get_by_login(login) is not None

    async def get_by_id(self, user_id: int, role: str) -> User | None:
        model = Student if role == "student" else Teacher
        return await self.session.get(model, user_id)

    async def add(self, user: User) -> User:
        self.session.add(user)
        await self.session.flush()
        return user

    async def create_student(
        self, login: str, password_hash: str, first_name: str, last_name: str
    ) -> Student:
        student = Student(
            login=login,
            password_hash=password_hash,
            first_name=first_name,
            last_name=last_name,
        )
        return await self.add(student)