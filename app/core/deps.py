from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.user import User, Student, Teacher
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService


async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> User:
    auth = AuthService(UserRepository(db))
    return await auth.require_user(request, db)


async def get_current_student(user: User = Depends(get_current_user)) -> Student:
    if not isinstance(user, Student):
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Только для студентов")
    return user


async def get_current_teacher(user: User = Depends(get_current_user)) -> Teacher:
    if not isinstance(user, Teacher):
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Только для преподавателей")
    return user