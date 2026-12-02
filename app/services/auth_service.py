from app.core.exceptions import BadRequest
from app.core.security import create_access_token, decode_access_token, hash_password, verify_password
from app.models import User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest


class AuthService:
    def __init__(self, users: UserRepository):
        self.users = users

    async def authenticate(self, data: LoginRequest) -> User | None:
        user = await self.users.get_by_login(data.login.strip())
        if user is None or not verify_password(data.password, user.password_hash):
            return None
        return user

    async def register(self, data: RegisterRequest) -> User:
        login = data.login.strip()
        if await self.users.login_exists(login):
            raise BadRequest("Пользователь с таким логином уже существует")
        return await self.users.create_student(
            login=login,
            password_hash=hash_password(data.password),
            first_name=data.first_name.strip(),
            last_name=data.last_name.strip(),
        )

    def issue_token(self, user: User) -> str:
        return create_access_token(str(user.id), user.role)

    async def current_user(self, token: str | None) -> User | None:
        if not token:
            return None
        payload = decode_access_token(token)
        if not payload:
            return None
        sub, role = payload.get("sub"), payload.get("role")
        if not sub or role not in ("student", "teacher"):
            return None
        try:
            return await self.users.get_by_id(int(sub), role)
        except (TypeError, ValueError):
            return None