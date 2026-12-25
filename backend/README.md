# ORVIA backend

FastAPI + SQLAlchemy backend. See the root README for the complete Windows/PostgreSQL/Ollama setup.

Run from this directory after PostgreSQL is available:

```powershell
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn api.main:app --reload
```

API docs: http://127.0.0.1:8000/docs

Tests (SQLite test database):

```powershell
$env:DATABASE_URL = "sqlite:///./orvia_test.db"
python -m pytest -q
```
