# BriefReady

BriefReady is an evidence-first project requirement intelligence MVP. It converts a pasted client request into traceable confirmed, unclear, and missing requirements, then provides an editable project brief and clarification questions.

## Quick start

### Backend
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
python -m uvicorn backend.main:app --reload --port 8000
```

### Frontend
```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Open `http://localhost:5173`.

## Environment
Copy `backend/.env.example` to `backend/.env`. The MVP is fully usable without `GEMINI_API_KEY`; this starts a clearly labelled deterministic demonstration mode.

| Variable | Purpose |
|---|---|
| GEMINI_API_KEY | Optional Gemini API key |
| GEMINI_MODEL | Optional Gemini model name |
| CORS_ORIGINS | Allowed frontend origins |
| DATABASE_URL | SQLAlchemy database URL |

## Architecture
The backend is a FastAPI REST API with SQLAlchemy and SQLite. The frontend is React, Vite, and TypeScript. Analysis is deterministic in demo mode and never converts unsupported wording into confirmed requirements.

```mermaid
flowchart LR
  A[Client Request] --> B[FastAPI Analyze Endpoint]
  B --> C[Evidence and Ambiguity Engine]
  C --> D[Requirements, Ambiguities, Dependencies]
  D --> E[SQLite Persistence]
  E --> F[React Dashboard and Editable Brief]
```

## API
- `POST /api/analyze`
- `GET /api/briefs`
- `GET /api/briefs/{id}`
- `PUT /api/briefs/{id}`
- `DELETE /api/briefs/{id}`
- `POST /api/briefs/{id}/decisions`
- `POST /api/briefs/{id}/compare`
- `GET /api/health`
- `POST /api/briefs/{id}/export?format=markdown|pdf`

Interactive API documentation is available at `http://localhost:8000/docs`.

## Streamlit GitHub deployment

The repository includes a Streamlit entry point at `app.py`.

To run it locally:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the local URL printed by Streamlit (normally `http://localhost:8501`).

To deploy from GitHub:

1. Create a GitHub repository under `rithik-sketch`.
2. Push this project to the repository, including `app.py` and `requirements.txt`.
3. Open Streamlit Community Cloud and sign in with GitHub.
4. Choose **Create app**.
5. Select the repository, choose the `main` branch, and set the main file path to `app.py`.
6. Click **Deploy** to receive your public `*.streamlit.app` URL.

## Testing
```powershell
.\.venv\Scripts\python.exe -m pytest backend/test_engine.py
cd frontend
npm.cmd test
npm.cmd run build
```

## Safety and limitations
- Pasted text is treated as untrusted input.
- The demo engine does not use an AI API key or claim live AI output.
- AI extraction should remain draft-quality; this MVP does not guarantee complete correctness.
- Authentication and multi-user authorization are not included.
- The SQLite database is intended for a local or controlled demonstration.
