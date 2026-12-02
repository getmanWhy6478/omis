import pytest
from httpx import ASGITransport, AsyncClient

from app.core.database import init_db
from app.main import app


@pytest.mark.asyncio
async def test_login_and_dashboard(tmp_path, monkeypatch):
    from app.core import config, database

    url = f"sqlite+aiosqlite:///{tmp_path / 'test.db'}"
    monkeypatch.setattr(config.settings, "DATABASE_URL", url)
    database.engine = database.create_async_engine(url)
    database.SessionFactory = database.async_sessionmaker(database.engine, expire_on_commit=False)
    await init_db()

    from app.core.security import hash_password
    from app.models import Student

    async with database.SessionFactory() as s:
        s.add(Student(login="stud", password_hash=hash_password("pass"), first_name="А", last_name="Б"))
        await s.commit()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        assert (await client.get("/")).status_code in (303, 307)
        response = await client.post("/login", data={"login": "stud", "password": "pass"})
        assert response.status_code == 303
        page = await client.get("/")
        assert page.status_code == 200 and "Главная страница" in page.text