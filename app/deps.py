from fastapi import Depends, Request

from app.core.config import settings
from app.core.exceptions import Forbidden, NotAuthenticated
from app.di import ApplicationInjector, get_injector
from app.models import Student, Teacher, User


async def get_current_user(
    request: Request, injector: ApplicationInjector = Depends(get_injector)
) -> User:
    user = await injector.auth_service.current_user(request.cookies.get(settings.COOKIE_NAME))
    if user is None:
        raise NotAuthenticated()
    return user


async def require_student(user: User = Depends(get_current_user)) -> Student:
    if not isinstance(user, Student):
        raise Forbidden("Раздел доступен только обучающимся")
    return user


async def require_teacher(user: User = Depends(get_current_user)) -> Teacher:
    if not isinstance(user, Teacher):
        raise Forbidden("Раздел доступен только преподавателям")
    return user