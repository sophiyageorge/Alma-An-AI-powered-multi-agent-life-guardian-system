# Alma — Multi-Agent Wellness & Lifestyle Platform

Alma is a full-stack wellness application for recording health readings and reflections, viewing personalized meal and exercise plans, and organizing groceries. It combines a React web client, a FastAPI backend, LangGraph workflow orchestration, SQLAlchemy persistence, and Groq-hosted language models.

> Alma provides wellness guidance and record keeping. It is not a medical device and does not replace professional or emergency care.

## Product screenshots

The repository already contains screenshots under [`screenshots/`](screenshots/). Add or replace project screenshots in that folder and reference them here using relative Markdown paths.

![Alma dashboard](screenshots/dashboard.png)

| Screen | Screenshot |
| --- | --- |
| Home and health overview | [`home page.png`](screenshots/home%20page.png) |
| Health readings | [`health_post.png`](screenshots/health_post.png) |
| Weekly meal plan | [`meal-plan.png`](screenshots/meal-plan.png) |
| Today's meals | [`todays%20meal.png`](screenshots/todays%20meal.png) |
| Grocery list | [`grocery-list.png`](screenshots/grocery-list.png) |
| Exercise plan | [`exercise.png`](screenshots/exercise.png) |
| Journal and reflection | [`journaling.png`](screenshots/journaling.png) |
| Critical health alert | [`critical-alert.png`](screenshots/critical-alert.png) |

## Features

- User registration and login with JWT bearer authentication.
- A personal profile for nutrition and wellness preferences.
- Health metric entry and history for heart rate, blood pressure, and oxygen saturation.
- Weekly meal plans, today's meals, and grocery lists.
- Background meal-plan refresh when meal-related profile preferences change.
- Exercise recommendations and plan history.
- Text-based mental-health check-ins and recorded voice journals.
- Speech transcription with Faster Whisper and supportive reflection analysis through Groq.
- Health anomaly checks and optional emergency messaging integrations.
- Alembic migrations and PostgreSQL persistence.

## Technology

| Area | Technology |
| --- | --- |
| Web frontend | React 19, Vite, Tailwind CSS, React Router |
| API | Python 3.12, FastAPI, Uvicorn, Pydantic |
| Orchestration | LangGraph (`StateGraph`) |
| Database | PostgreSQL, SQLAlchemy, psycopg2, Alembic |
| AI | Groq API; configured model is `openai/gpt-oss-20b` |
| Voice transcription | Faster Whisper with PyAV (`av>=11,<19`) |
| Deployment | Vercel frontend, Render backend, Supabase PostgreSQL |
| Containers | Docker and Docker Compose |
| Optional notifications | Twilio integration |

## How the application works

1. The React app sends API requests to FastAPI. After login, it sends the JWT in the `Authorization` header.
2. Registration creates a row in Alma's own `users` table, a default profile, and starter records. Authentication is handled by Alma; Supabase Auth is not used.
3. Health readings are submitted to `POST /health/health-metrics/`. After saving the reading, that route builds and invokes the LangGraph workflow in `backend/app/orchestrator/graph.py`.
4. The active graph begins at the health agent, checks the emergency result, then continues through nutrition, exercise, and mental-health agents when normal routing allows it. A critical result can end the workflow early.
5. Profile edits save immediately. Changes to nutrition inputs schedule a background meal-plan refresh; that is separate from rebuilding and invoking the full health workflow.
6. Text check-ins and voice journals use dedicated API routes. Voice uploads are transcribed with Faster Whisper, analyzed by the configured LLM, and persisted to PostgreSQL.
7. SQLAlchemy models store user and wellness records. Alembic migrations manage the database schema; application startup does not create tables automatically.

## Repository layout

```text
backend/
  app/
    agents/                 Health, nutrition, exercise, journal, safety agents
    core/                   Logging and shared application utilities
    llm/                    Groq client and response handling
    models/                 SQLAlchemy ORM models
    orchestrator/           LangGraph state, graph, and workflow services
    routers/                FastAPI routes
    schemas/                Request, response, and agent-output schemas
    services/               Persistence, generation, and integration services
  alembic/                  Database migrations
  docs/                     Database and deployment notes
  scripts/                  Database checks and guarded migration utilities
  requirements.txt
  Dockerfile
frontend/
  multi-agent-frontend/
    src/                    React pages, components, hooks, and API clients
    .env.example
screenshots/                Existing application screenshots for this README
k8s/                        Kubernetes manifests
```

## Run locally

### Requirements

- Python 3.12
- Node.js and npm
- PostgreSQL (or a development database supported by the backend configuration)
- A Groq API key for AI-generated responses

### Configure the backend

From the repository root, create the backend environment file:

```powershell
Copy-Item backend/.env.example backend/.env
```

Set these values in `backend/.env`:

```env
APP_ENV=development
DATABASE_URL=postgresql+psycopg2://username:password@localhost:5432/alma
JWT_SECRET_KEY=replace-with-a-long-random-local-secret
GROQ_API_KEY=your-groq-api-key
FRONTEND_ORIGINS=http://localhost:5173
```

Use your own local PostgreSQL credentials. URL-encode reserved characters in database passwords. Keep `.env` private; never commit secrets or put database credentials in the React app.

Install dependencies, apply the migrations, and start FastAPI:

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

The API's interactive documentation is available at `http://127.0.0.1:8000/docs` while the backend is running.

### Configure the frontend

In a second terminal:

```powershell
Copy-Item frontend/multi-agent-frontend/.env.example frontend/multi-agent-frontend/.env
```

For local development, set this in `frontend/multi-agent-frontend/.env`:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Then start Vite:

```powershell
cd frontend/multi-agent-frontend
npm install
npm run dev
```

Open the local URL printed by Vite (normally `http://localhost:5173`). The API's `FRONTEND_ORIGINS` must include that exact origin.

## Database and migrations

The backend reads `DATABASE_URL` from its environment and uses SQLAlchemy with `psycopg2`. Production is configured for PostgreSQL, including Supabase PostgreSQL. Connection settings and safe connection-pool defaults are centralized in `backend/app/database.py`.

Alembic reads the same database URL and model metadata. To inspect migration state:

```powershell
cd backend
python -m alembic current
python -m alembic history
```

To apply pending migrations to the database selected by `DATABASE_URL`:

```powershell
python -m alembic upgrade head
```

Review the target database and migration history before applying changes. See [`backend/docs/supabase-postgres.md`](backend/docs/supabase-postgres.md) for Supabase connection and safe data-transfer guidance.

## API overview

All data routes require a valid bearer token unless the route is registration, login, or health check.

| Purpose | Routes |
| --- | --- |
| Register and log in | `POST /users/register`, `POST /users/login` |
| User profile | `GET /profile/{user_id}`, `PUT /profile/{user_id}` |
| Profile meal refresh | `GET /profile/{user_id}/nutrition-refresh-status`, `POST /profile/{user_id}/nutrition-refresh` |
| Create health reading | `POST /health/health-metrics/` |
| Health history | `GET /api/health/metrics`, `GET /api/health/metrics/{metric_type}` |
| Nutrition | `GET /api/nutrition/today`, `GET /api/nutrition/history`, `GET /api/nutrition/plans/{plan_id}` |
| Exercise | `GET /api/exercise/today`, `GET /api/exercise/history`, `GET /api/exercise/plans/{plan_id}` |
| Grocery list | `GET /api/grocery/current`, `GET /api/grocery/history` |
| Text journal | `POST /api/mental-health/journal`, `GET /api/mental-health/today`, `GET /api/mental-health/history` |
| Voice journal | `POST /stt/transcribe` (multipart audio upload) |
| Backend readiness | `GET /healthz` |

For request and response schemas, use the running FastAPI documentation at `/docs`.

## Deployment

- **Frontend:** deploy `frontend/multi-agent-frontend` to Vercel. Set `VITE_API_BASE_URL` to the public Render API base URL.
- **Backend:** deploy the `backend` directory using `backend/Dockerfile` on Render. Configure its secrets and `DATABASE_URL` in the Render service environment.
- **Database:** use Supabase PostgreSQL as an external database. The backend needs the database connection string; the frontend does not.
- **CORS:** the backend allows the known Alma Vercel origins plus comma-separated values from `FRONTEND_ORIGINS`. Set origins to exact `https://...` origins without a trailing slash.
- **Migrations:** apply Alembic migrations deliberately to the database used by the deployment. Do not assume the schema is created on app startup.

The repository also contains legacy CI/CD configuration under `.github/workflows/`; review that workflow separately before changing AWS deployment behavior.

## Environment variables

| Variable | Used by | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | Backend | PostgreSQL connection URL |
| `JWT_SECRET_KEY` | Backend | Signs authentication tokens; use a long, private production secret |
| `GROQ_API_KEY` | Backend | Calls Groq for generated wellness responses |
| `FRONTEND_ORIGINS` | Backend | Optional comma-separated allowed browser origins |
| `VITE_API_BASE_URL` | Frontend build | Public base URL for the FastAPI service |
| `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_POOL_TIMEOUT`, `DB_POOL_RECYCLE`, `DB_CONNECT_TIMEOUT` | Backend | Optional SQLAlchemy/PostgreSQL connection-pool settings |
| `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_PHONE_NUMBER` | Backend | Optional Twilio notification integration |

Never place backend secrets, JWT signing keys, Groq keys, Twilio credentials, or database URLs in frontend variables.

## Tests

The backend tests are in `backend/tests/`. Run them from the repository root after configuring the test environment:

```powershell
$env:APP_ENV = "test"
pytest backend/tests
```

Do not point tests at production data. Configure `TEST_DATABASE_URL` for a dedicated test database.

## Screenshots

To add a new product screenshot, save the image in `screenshots/` and add a relative Markdown reference, for example:

```markdown
![Profile page](screenshots/profile.png)
```

