#Реализация объектной модели из ЛР №1
**Исходная объектная модель**: [ссылка на модель](https://docs.google.com/document/d/10iqi5sbhH7QsDcOO9AT7mMZSBnpZuP_IPn4zfxN-K9s/edit?tab=t.0)
Python 3.12, интерфейс на HTML/CSS/JavaScript (серверный рендеринг через Jinja2), данные в SQLite через SQLAlchemy ORM. Веб-фреймворк — FastAPI, ASGI-сервер — uvicorn. Аутентификация — JWT-токены в httpOnly cookies. Миграции БД — Alembic. Внешние зависимости перечислены в requirements.txt.
Интерфейс повторяет макеты из ЛР №1 (цвета #2563EB/#F8FAFC, шрифт Segoe UI, скругления 8–16px). Окно — браузерная вкладка, адаптивная вёрстка до 1200px. Видео и изображения не хранятся как файлы — в модели это строки (URL или текст содержимого), поэтому вместо плеера показывается блок с описанием материала.
## Вход
Тестовые аккаунты (создаются командой python -m app.seed):
| Логин | Пароль | Роль | Что открывается |
| :--- | :--- | :--- | :--- |
|teacher | teacher | Teacher | Панель преподавателя (1 курс, 3 студента, 1 работа на проверке)
student | student | Student | Главная обучающегося (2 курса, 1 задание на проверке)
Новый пользователь регистрируется на странице /register (имя, фамилия, логин, пароль); роль у всех новых пользователей — Student. Преподаватели создаются через seed.py (в текущей версии — хардкод, в направлениях развития — отдельная подсистема администрирования).
Сменить пользователя можно кнопкой «Выйти» в шапке — после этого открывается экран входа. Выход из программы — закрытие вкладки браузера (кнопки «Выход» в макетах нет).

## Структура

app/main.py — точка входа (<<main>>), создание FastAPI-приложения, регистрация маршрутов из контроллеров, обработчики исключений.
app/di.py — ApplicationInjector (стереотип <<injector>>), DI-контейнер, собирающий граф зависимостей: репозитории → сервисы → контроллеры → UI.
app/deps.py — зависимости FastAPI (get_current_user, require_student, require_teacher).
app/core/ — конфигурация (config.py), БД (database.py), безопасность (security.py), исключения (exceptions.py), шаблонизатор (templating.py).
app/models/ — <<data>>-классы (user.py, course.py, material.py, assessment.py); полиморфизм через __abstract__ = True (User) и polymorphic_on='type' (Assessment).
app/schemas/ — Pydantic DTO (auth.py, course.py, view.py).
app/repositories/ — 10 репозиториев (UserRepository, CourseRepository, EnrollmentRepository, MaterialRepository, AssessmentRepository, QuestionRepository, AnswerOptionRepository, SubmissionRepository, QuestionResponseRepository, ResultRepository).
app/controllers/ — 5 контроллеров (AuthController, CourseController, ContentController, AssessmentController, ResultController).
app/services/ — 8 сервисов (AuthService, AccessControlService, CourseService, MaterialService, AssignmentService, TestService, ResultService, DashboardService).
app/ui/ — LearningPlatformUI (методы showLogin, showDashboard, showCourses, showAssessment, showResult, showMaterial, showResults, showProfile и др.).
app/templates/ — Jinja2-шаблоны (HTML-страницы из макетов + дополнительные).
app/static/ — CSS, JS (модалки подтверждения, wizard теста).
migrations/ — Alembic-миграции.

## Реализация
### Что добавлено самостоятельно (для работоспособности)
Поскольку на диаграммах не хватает базовых механизмов, в код добавлены:
* Промежуточные сущности: Enrollment (запись на курс с датой), MaterialProgress (статус изучения материала), Submission (попытка сдачи), QuestionResponse (ответ на вопрос).
* Полиморфизм Assessment: Assignment и Test наследуют Assessment через polymorphic_on='type' — единая таблица с discriminator-колонкой.
* Последовательное прохождение: Логика «всё до первого незавершённого — done, он — current, далее — locked» реализована в CourseService.item_statuses(). На диаграммах этого нет.
* Автопроверка тестов: TestService.evaluate() сравнивает ответы с AnswerOption.is_correct и создаёт AssessmentResult со статусом graded. На ER нет сущностей для вопросов и ответов.
* Ручная проверка заданий: AssignmentService.review() выставляет оценку и комментарий, меняет статус на graded. На ER Результат связан только с Заданием, но не хранит статус проверки.
* DI-контейнер: ApplicationInjector собирает граф зависимостей: репозитории → сервисы → контроллеры → UI. На диаграмме классов показан, но без деталей реализации.
* JWT-аутентификация: Токены в httpOnly cookies, декодирование через python-jose. На диаграммах механизм аутентификации не описан.
* Миграции БД: Alembic для управления схемой. На диаграммах нет упоминания миграций.
* Тестовые данные: seed.py создаёт 5 преподавателей, 4 студента, 6 курсов, 15 материалов, 3 задания, 2 теста, 18 вариантов ответов, 3 попытки сдачи. На диаграммах нет упоминания начальных данных.
* Пошаговый wizard для тестов: На макете показан тест с одним вопросом и таймером. В коде реализован клиентский wizard с навигацией «Назад/Далее», таймером обратного отсчёта и автоотправкой по истечении времени.
* Модальное подтверждение отправки: На диаграмме состояний «Подтверждение отправки» — отдельное состояние. В коде — универсальная модалка confirm.js, подключаемая через атрибут data-confirm.
* Пересдача теста: Кнопка «Пройти тест заново» на странице результатов теста, открывающая wizard с параметром ?retake=1.
* История оценок: Таблица «История оценок» со столбцами Курс/Тип/Название/Дата/Балл/Статус и ссылкой «Подробнее →» на /assessments/{id}.