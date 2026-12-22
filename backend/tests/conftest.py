import os
import tempfile
from pathlib import Path

import pytest

# Red de seguridad: si algo abre la base al importar la app, que sea una temporal y no data/app.db
_TMP = Path(tempfile.mkdtemp(prefix="espacios-test-"))
os.environ["DATABASE_PATH"] = str(_TMP / "test.db")

from fastapi.testclient import TestClient  # noqa: E402

from app import db as app_db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """Cliente con una base nueva (esquema + datos de ejemplo) para cada test."""
    monkeypatch.setattr(app_db, "DATABASE_PATH", str(tmp_path / "test.db"))
    with TestClient(app) as c:
        yield c


def como(usuario_id: str) -> dict:
    """Headers para actuar como un usuario del seed."""
    return {"X-User-Id": usuario_id}
