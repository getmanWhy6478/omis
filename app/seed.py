import asyncio
from datetime import date, timedelta

from sqlalchemy import func, select

from app.core.database import SessionFactory, init_db
from app.core.security import hash_password
from app.models import (
    AnswerOption,
    AssessmentResult,
    Assignment,
    Course,
    Enrollment,
    Material,
    MaterialProgress,
    Question,
    QuestionResponse,
    Student,
    Submission,
    Teacher,
    Test,
)


async def _already_seeded() -> bool:
    async with SessionFactory() as s:
        return (await s.execute(select(func.count(Teacher.id)))).scalar() > 0


async def seed() -> None:
    await init_db()
    if await _already_seeded():
        print("⚠️  База уже заполнена — пропуск.")
        return

    async with SessionFactory() as s:
        # ========== ПОЛЬЗОВАТЕЛИ ==========
        teachers = [
            Teacher(login="teacher", password_hash=hash_password("teacher"),
                    first_name="Иван", last_name="Иванов"),
            Teacher(login="petrov", password_hash=hash_password("petrov"),
                    first_name="Пётр", last_name="Петров"),
            Teacher(login="sergey", password_hash=hash_password("sergey"),
                    first_name="Сергей", last_name="Сидоров"),
            Teacher(login="mikhail", password_hash=hash_password("mikhail"),
                    first_name="Михаил", last_name="Михайлов"),
            Teacher(login="dmitry", password_hash=hash_password("dmitry"),
                    first_name="Дмитрий", last_name="Дмитриев"),
        ]
        students = [
            Student(login="student", password_hash=hash_password("student"),
                    first_name="Александр", last_name="Иванов"),
            Student(login="alexey", password_hash=hash_password("alexey"),
                    first_name="Алексей", last_name="Смирнов"),
            Student(login="maria", password_hash=hash_password("maria"),
                    first_name="Мария", last_name="Кузнецова"),
            Student(login="elena", password_hash=hash_password("elena"),
                    first_name="Елена", last_name="Попова"),
        ]
        s.add_all(teachers + students)
        await s.flush()

        t_ivanov, t_petrov, t_sergey, t_mikhail, t_dmitry = teachers
        st_alex, st_alexey, st_maria, st_elena = students

        # ========== КУРСЫ ==========
        courses = [
            Course(title="Введение в архитектуру ПО",
                   description="Основы проектирования программных систем, паттерны и принципы SOLID.",
                   category="Программирование", teacher_id=t_ivanov.id),
            Course(title="Алгоритмы и структуры данных",
                   description="Сортировки, графы, деревья, динамическое программирование.",
                   category="Алгоритмы", teacher_id=t_petrov.id),
            Course(title="Реляционные базы данных",
                   description="SQL, нормализация, индексы, транзакции и оптимизация запросов.",
                   category="Базы данных", teacher_id=t_sergey.id),
            Course(title="Современный фронтенд",
                   description="HTML5, CSS3, JavaScript, React и современные подходы к вёрстке.",
                   category="Веб-разработка", teacher_id=t_mikhail.id),
            Course(title="Основы CI/CD",
                   description="Автоматизация сборки, тестирования и развёртывания приложений.",
                   category="DevOps", teacher_id=t_dmitry.id),
            Course(title="Кибербезопасность",
                   description="Основы информационной безопасности, криптография, защита данных.",
                   category="Безопасность", teacher_id=t_dmitry.id),
        ]
        s.add_all(courses)
        await s.flush()
        c_arch, c_algo, c_db, c_fe, c_cicd, c_sec = courses

        # ========== МАТЕРИАЛЫ ==========
        materials = [
            # Курс "Архитектура ПО"
            Material(course_id=c_arch.id, module_number=1, module_title="Введение",
                     title="Лекция: Что такое архитектура ПО", kind="video",
                     duration_minutes=40, order_index=1,
                     content="Архитектура ПО — это фундаментальные структуры системы, определяющие её поведение и развитие."),
            Material(course_id=c_arch.id, module_number=2, module_title="Принципы",
                     title="Статья: Coupling и Cohesion", kind="text",
                     duration_minutes=15, order_index=1,
                     content="Связность (coupling) и сцепление (cohesion) — две ключевые метрики качества архитектуры."),
            Material(course_id=c_arch.id, module_number=3, module_title="Слои и уровни",
                     title="Лекция: Трёхуровневая архитектура", kind="video",
                     duration_minutes=45, order_index=1,
                     content="Слой представления, слой бизнес-логики, слой доступа к данным."),
            Material(course_id=c_arch.id, module_number=3, module_title="Слои и уровни",
                     title="Статья: Принципы SOLID", kind="text",
                     duration_minutes=15, order_index=2,
                     content="SRP, OCP, LSP, ISP, DIP — пять принципов объектно-ориентированного проектирования."),
            Material(course_id=c_arch.id, module_number=4, module_title="Паттерны",
                     title="Лекция: Порождающие паттерны", kind="video",
                     duration_minutes=50, order_index=1,
                     content="Factory Method, Abstract Factory, Builder, Singleton, Prototype."),
            Material(course_id=c_arch.id, module_number=4, module_title="Паттерны",
                     title="Лекция: Структурные паттерны", kind="video",
                     duration_minutes=55, order_index=2,
                     content="Adapter, Facade, Decorator, Composite, Proxy."),

            # Курс "Алгоритмы"
            Material(course_id=c_algo.id, module_number=1, module_title="Сложность",
                     title="Лекция: Асимптотический анализ", kind="video",
                     duration_minutes=40, order_index=1,
                     content="O-нотация, оценка времени и памяти алгоритмов."),
            Material(course_id=c_algo.id, module_number=1, module_title="Сложность",
                     title="Статья: Сортировки", kind="text",
                     duration_minutes=20, order_index=2,
                     content="Пузырьковая, быстрая, слиянием — сравнение сложности."),
            Material(course_id=c_algo.id, module_number=2, module_title="Деревья",
                     title="Лекция: Бинарные деревья поиска", kind="video",
                     duration_minutes=45, order_index=1,
                     content="Операции вставки, поиска, удаления в BST."),

            # Курс "Базы данных"
            Material(course_id=c_db.id, module_number=1, module_title="Основы SQL",
                     title="Лекция: SELECT, JOIN, GROUP BY", kind="video",
                     duration_minutes=50, order_index=1,
                     content="Базовые конструкции SQL для выборки и агрегации данных."),
            Material(course_id=c_db.id, module_number=2, module_title="Нормализация",
                     title="Статья: Нормальные формы", kind="text",
                     duration_minutes=25, order_index=1,
                     content="1NF, 2NF, 3NF, BCNF — пошаговое приведение к нормальным формам."),

            # Курс "Фронтенд"
            Material(course_id=c_fe.id, module_number=1, module_title="HTML и CSS",
                     title="Лекция: Семантическая вёрстка", kind="video",
                     duration_minutes=35, order_index=1,
                     content="Использование семантических тегов HTML5 для доступности и SEO."),
            Material(course_id=c_fe.id, module_number=2, module_title="JavaScript",
                     title="Статья: ES6+ фичи", kind="text",
                     duration_minutes=20, order_index=1,
                     content="Деструктуризация, spread, async/await, модули."),

            # Курс "CI/CD"
            Material(course_id=c_cicd.id, module_number=1, module_title="Введение в CI/CD",
                     title="Лекция: Что такое непрерывная интеграция", kind="video",
                     duration_minutes=30, order_index=1,
                     content="Принципы CI/CD, инструменты (GitLab CI, GitHub Actions, Jenkins)."),

            # Курс "Кибербезопасность"
            Material(course_id=c_sec.id, module_number=1, module_title="Основы ИБ",
                     title="Лекция: Триадa CIA", kind="video",
                     duration_minutes=40, order_index=1,
                     content="Confidentiality, Integrity, Availability — базовые принципы ИБ."),
        ]
        s.add_all(materials)
        await s.flush()

        # ========== ОЦЕНИВАНИЯ ==========
        # Задания (ручная проверка)
        a_arch = Assignment(course_id=c_arch.id, module_number=3,
                            title="Практика: Проектирование слоёв",
                            description="Спроектируйте трёхуровневую архитектуру интернет-магазина, опишите ответственность слоёв.",
                            deadline=date.today() + timedelta(days=14), max_score=100)
        a_algo = Assignment(course_id=c_algo.id, module_number=1,
                            title="Задачи на сортировки",
                            description="Реализуйте быструю сортировку и оцените её сложность.",
                            deadline=date.today() + timedelta(days=7), max_score=50)
        a_db = Assignment(course_id=c_db.id, module_number=1,
                          title="SQL-запросы",
                          description="Напишите 5 запросов разной сложности по схеме «Университет».",
                          deadline=date.today() + timedelta(days=10), max_score=80)
        s.add_all([a_arch, a_algo, a_db])
        await s.flush()

        # Тесты (автопроверка)
        t_arch = Test(course_id=c_arch.id, module_number=3,
                      title="Тест: Слои и модули",
                      description="Проверка понимания слоёв и принципов SOLID.",
                      duration_minutes=20, max_score=3)
        t_algo = Test(course_id=c_algo.id, module_number=1,
                      title="Тест: Сложность алгоритмов",
                      description="Оценка понимания O-нотации.",
                      duration_minutes=15, max_score=3)
        s.add_all([t_arch, t_algo])
        await s.flush()

        # Вопросы и варианты ответов
        questions_arch = [
            Question(assessment_id=t_arch.id, text="Что такое слой в архитектуре ПО?",
                     order_index=1, score=1),
            Question(assessment_id=t_arch.id, text="Какой принцип SOLID требует единственной ответственности?",
                     order_index=2, score=1),
            Question(assessment_id=t_arch.id, text="Что такое coupling?",
                     order_index=3, score=1),
        ]
        questions_algo = [
            Question(assessment_id=t_algo.id, text="Какая сложность быстрой сортировки в среднем?",
                     order_index=1, score=1),
            Question(assessment_id=t_algo.id, text="Какая сложность поиска в BST?",
                     order_index=2, score=1),
            Question(assessment_id=t_algo.id, text="Что такое O(n log n)?",
                     order_index=3, score=1),
        ]
        s.add_all(questions_arch + questions_algo)
        await s.flush()

        # Варианты ответов
        options = [
            # q1: слой
            AnswerOption(question_id=questions_arch[0].id, text="Горизонтальное разделение кода по ответственности",
                         is_correct=True, order_index=1),
            AnswerOption(question_id=questions_arch[0].id, text="Класс с одним методом",
                         is_correct=False, order_index=2),
            AnswerOption(question_id=questions_arch[0].id, text="Функция в программе",
                         is_correct=False, order_index=3),
            # q2: SRP
            AnswerOption(question_id=questions_arch[1].id, text="Single Responsibility",
                         is_correct=True, order_index=1),
            AnswerOption(question_id=questions_arch[1].id, text="Open/Closed",
                         is_correct=False, order_index=2),
            AnswerOption(question_id=questions_arch[1].id, text="Dependency Inversion",
                         is_correct=False, order_index=3),
            # q3: coupling
            AnswerOption(question_id=questions_arch[2].id, text="Степень зависимости между модулями",
                         is_correct=True, order_index=1),
            AnswerOption(question_id=questions_arch[2].id, text="Количество функций в классе",
                         is_correct=False, order_index=2),
            AnswerOption(question_id=questions_arch[2].id, text="Скорость выполнения программы",
                         is_correct=False, order_index=3),
            # q4: быстрая сортировка
            AnswerOption(question_id=questions_algo[0].id, text="O(n log n)",
                         is_correct=True, order_index=1),
            AnswerOption(question_id=questions_algo[0].id, text="O(n²)",
                         is_correct=False, order_index=2),
            AnswerOption(question_id=questions_algo[0].id, text="O(n)",
                         is_correct=False, order_index=3),
            # q5: BST
            AnswerOption(question_id=questions_algo[1].id, text="O(log n) в среднем",
                         is_correct=True, order_index=1),
            AnswerOption(question_id=questions_algo[1].id, text="O(1)",
                         is_correct=False, order_index=2),
            AnswerOption(question_id=questions_algo[1].id, text="O(n²)",
                         is_correct=False, order_index=3),
            # q6: O(n log n)
            AnswerOption(question_id=questions_algo[2].id, text="Линейно-логарифмическая сложность",
                         is_correct=True, order_index=1),
            AnswerOption(question_id=questions_algo[2].id, text="Квадратичная сложность",
                         is_correct=False, order_index=2),
            AnswerOption(question_id=questions_algo[2].id, text="Константная сложность",
                         is_correct=False, order_index=3),
        ]
        s.add_all(options)
        await s.flush()

        # ========== ЗАПИСЬ СТУДЕНТОВ НА КУРСЫ ==========
        enrollments = [
            # st_alex (student) — на 2 курсах
            Enrollment(student_id=st_alex.id, course_id=c_arch.id),
            Enrollment(student_id=st_alex.id, course_id=c_algo.id),
            # st_alexey — на 3 курсах
            Enrollment(student_id=st_alexey.id, course_id=c_arch.id),
            Enrollment(student_id=st_alexey.id, course_id=c_algo.id),
            Enrollment(student_id=st_alexey.id, course_id=c_db.id),
            # st_maria — на 2 курсах
            Enrollment(student_id=st_maria.id, course_id=c_arch.id),
            Enrollment(student_id=st_maria.id, course_id=c_fe.id),
            # st_elena — на 3 курсах
            Enrollment(student_id=st_elena.id, course_id=c_algo.id),
            Enrollment(student_id=st_elena.id, course_id=c_db.id),
            Enrollment(student_id=st_elena.id, course_id=c_cicd.id),
        ]
        s.add_all(enrollments)
        await s.flush()

        e_alex_arch, e_alex_algo = enrollments[0], enrollments[1]
        e_alexey_arch, e_alexey_algo, e_alexey_db = enrollments[2], enrollments[3], enrollments[4]
        e_maria_arch, e_maria_fe = enrollments[5], enrollments[6]
        e_elena_algo, e_elena_db, e_elena_cicd = enrollments[7], enrollments[8], enrollments[9]

        # ========== ПРОГРЕСС ПО МАТЕРИАЛАМ ==========
        # st_alex на c_arch: 2 материала пройдено, 1 в процессе, остальные заблокированы
        arch_materials = [m for m in materials if m.course_id == c_arch.id]
        progress_alex_arch = [
            MaterialProgress(enrollment_id=e_alex_arch.id, material_id=arch_materials[0].id, status="done"),
            MaterialProgress(enrollment_id=e_alex_arch.id, material_id=arch_materials[1].id, status="done"),
            MaterialProgress(enrollment_id=e_alex_arch.id, material_id=arch_materials[2].id, status="done"),
            # 4-й материал — current (не добавляем запись, статус вычисляется)
        ]
        # st_alexey на c_algo: 1 материал пройден
        algo_materials = [m for m in materials if m.course_id == c_algo.id]
        progress_alexey_algo = [
            MaterialProgress(enrollment_id=e_alexey_algo.id, material_id=algo_materials[0].id, status="done"),
        ]
        # st_maria на c_arch: 3 материала пройдено
        progress_maria_arch = [
            MaterialProgress(enrollment_id=e_maria_arch.id, material_id=arch_materials[0].id, status="done"),
            MaterialProgress(enrollment_id=e_maria_arch.id, material_id=arch_materials[1].id, status="done"),
            MaterialProgress(enrollment_id=e_maria_arch.id, material_id=arch_materials[2].id, status="done"),
            MaterialProgress(enrollment_id=e_maria_arch.id, material_id=arch_materials[3].id, status="done"),
        ]
        # st_elena на c_algo: 2 материала пройдено
        progress_elena_algo = [
            MaterialProgress(enrollment_id=e_elena_algo.id, material_id=algo_materials[0].id, status="done"),
            MaterialProgress(enrollment_id=e_elena_algo.id, material_id=algo_materials[1].id, status="done"),
        ]
        s.add_all(progress_alex_arch + progress_alexey_algo + progress_maria_arch + progress_elena_algo)
        await s.flush()

        # ========== SUBMISSIONS (попытки сдачи) ==========
        # 1. st_alex сдал задание a_arch — на проверке (pending)
        sub_alex_arch = Submission(
            assessment_id=a_arch.id, enrollment_id=e_alex_arch.id,
            content="Предлагаю трёхуровневую архитектуру:\n"
                    "1. Presentation Layer — REST API контроллеры\n"
                    "2. Business Logic Layer — сервисы доменной логики\n"
                    "3. Data Access Layer — репозитории SQLAlchemy"
        )
        # 2. st_alexey сдал задание a_algo — оценено (graded)
        sub_alexey_algo = Submission(
            assessment_id=a_algo.id, enrollment_id=e_alexey_algo.id,
            content="Реализовал quicksort с выбором опорного элемента по медиане трёх. "
                    "Средняя сложность O(n log n), худшая O(n²)."
        )
        # 3. st_maria сдала тест t_arch — автопроверка (graded)
        sub_maria_test = Submission(
            assessment_id=t_arch.id, enrollment_id=e_maria_arch.id,
            content=""  # для тестов content пустой
        )
        s.add_all([sub_alex_arch, sub_alexey_algo, sub_maria_test])
        await s.flush()

        # ========== QUESTION RESPONSES (ответы на вопросы теста) ==========
        # st_maria ответила на тест t_arch: 2 правильных, 1 неправильный → 2/3 баллов
        q1_correct = next(o for o in options if o.question_id == questions_arch[0].id and o.is_correct)
        q2_correct = next(o for o in options if o.question_id == questions_arch[1].id and o.is_correct)
        q3_wrong = next(o for o in options if o.question_id == questions_arch[2].id and not o.is_correct)
        responses_maria = [
            QuestionResponse(submission_id=sub_maria_test.id,
                             question_id=questions_arch[0].id, selected_option_id=q1_correct.id),
            QuestionResponse(submission_id=sub_maria_test.id,
                             question_id=questions_arch[1].id, selected_option_id=q2_correct.id),
            QuestionResponse(submission_id=sub_maria_test.id,
                             question_id=questions_arch[2].id, selected_option_id=q3_wrong.id),
        ]
        s.add_all(responses_maria)
        await s.flush()

        # ========== ASSESSMENT RESULTS ==========
        # 1. st_alex: задание a_arch — на проверке
        result_alex_arch = AssessmentResult(
            submission_id=sub_alex_arch.id, enrollment_id=e_alex_arch.id,
            assessment_id=a_arch.id, score=0, max_score=a_arch.max_score,
            status="pending"
        )
        # 2. st_alexey: задание a_algo — оценено
        result_alexey_algo = AssessmentResult(
            submission_id=sub_alexey_algo.id, enrollment_id=e_alexey_algo.id,
            assessment_id=a_algo.id, score=45, max_score=a_algo.max_score,
            status="graded", teacher_comment="Хорошая реализация, но не учтён случай с уже отсортированным массивом.",
            graded_at=date.today()
        )
        # 3. st_maria: тест t_arch — автопроверка (2/3)
        result_maria_test = AssessmentResult(
            submission_id=sub_maria_test.id, enrollment_id=e_maria_arch.id,
            assessment_id=t_arch.id, score=2, max_score=t_arch.max_score,
            status="graded", teacher_comment="",
            graded_at=date.today()
        )
        s.add_all([result_alex_arch, result_alexey_algo, result_maria_test])
        await s.commit()

        # ========== СТАТИСТИКА ==========
        stats = {
            "Teacher": (await s.execute(select(func.count(Teacher.id)))).scalar(),
            "Student": (await s.execute(select(func.count(Student.id)))).scalar(),
            "Course": (await s.execute(select(func.count(Course.id)))).scalar(),
            "Enrollment": (await s.execute(select(func.count(Enrollment.id)))).scalar(),
            "Material": (await s.execute(select(func.count(Material.id)))).scalar(),
            "MaterialProgress": (await s.execute(select(func.count(MaterialProgress.id)))).scalar(),
            "Assignment": (await s.execute(select(func.count(Assignment.id)))).scalar(),
            "Test": (await s.execute(select(func.count(Test.id)))).scalar(),
            "Question": (await s.execute(select(func.count(Question.id)))).scalar(),
            "AnswerOption": (await s.execute(select(func.count(AnswerOption.id)))).scalar(),
            "Submission": (await s.execute(select(func.count(Submission.id)))).scalar(),
            "QuestionResponse": (await s.execute(select(func.count(QuestionResponse.id)))).scalar(),
            "AssessmentResult": (await s.execute(select(func.count(AssessmentResult.id)))).scalar(),
        }

        print("✅ База данных заполнена тестовыми данными:")
        print(f"   Преподавателей: {stats['Teacher']}")
        print(f"   Студентов: {stats['Student']}")
        print(f"   Курсов: {stats['Course']}")
        print(f"   Записей на курсы: {stats['Enrollment']}")
        print(f"   Материалов: {stats['Material']}")
        print(f"   Прогресса: {stats['MaterialProgress']}")
        print(f"   Заданий: {stats['Assignment']}")
        print(f"   Тестов: {stats['Test']}")
        print(f"   Вопросов: {stats['Question']}")
        print(f"   Вариантов ответов: {stats['AnswerOption']}")
        print(f"   Попыток сдачи: {stats['Submission']}")
        print(f"   Ответов на вопросы: {stats['QuestionResponse']}")
        print(f"   Результатов: {stats['AssessmentResult']}")
        print()
        print("📝 Тестовые учётные записи:")
        print("   Преподаватели:")
        print("     teacher / teacher   (Иван Иванов)")
        print("     petrov  / petrov    (Пётр Петров)")
        print("     sergey  / sergey    (Сергей Сидоров)")
        print("     mikhail / mikhail   (Михаил Михайлов)")
        print("     dmitry  / dmitry    (Дмитрий Дмитриев)")
        print("   Студенты:")
        print("     student / student   (Александр Иванов) — 2 курса, 1 задание на проверке")
        print("     alexey  / alexey    (Алексей Смирнов)  — 3 курса, 1 задание оценено")
        print("     maria   / maria     (Мария Кузнецова)  — 2 курса, 1 тест пройден (2/3)")
        print("     elena   / elena     (Елена Попова)     — 3 курса, без попыток")


if __name__ == "__main__":
    asyncio.run(seed())