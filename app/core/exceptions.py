class NotAuthenticated(Exception):
    """Пользователь не вошёл — редирект на /login."""


class AppError(Exception):
    status_code = 400
    message = "Некорректный запрос"

    def __init__(self, message: str | None = None):
        if message:
            self.message = message
        super().__init__(self.message)


class BadRequest(AppError):
    status_code = 400


class Forbidden(AppError):
    status_code = 403
    message = "Доступ запрещён"


class NotFound(AppError):
    status_code = 404
    message = "Страница не найдена"