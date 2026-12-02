 import os
import tempfile

# Ensure unit/integration tests use isolated SQLite rather than external Supabase network
_tmp_db = os.path.join(tempfile.gettempdir(), "smartstore_test_lifespan.db")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db}"
os.environ["SUPABASE_URL"] = ""
os.environ["SUPABASE_SERVICE_ROLE_KEY"] = ""
os.environ["SUPABASE_JWT_SECRET"] = ""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
from app.main import app
from app.scripts.seed_data import seed_all


@pytest.fixture(scope="module")
def test_db_session_factory(tmp_path_factory):
    db_file = tmp_path_factory.mktemp("db") / "test_smartstore.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    db = TestingSessionLocal()
    seed_all(db)
    db.close()
    return TestingSessionLocal


@pytest.fixture(scope="module")
def client(test_db_session_factory):
    def override_get_db():
        db = test_db_session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
