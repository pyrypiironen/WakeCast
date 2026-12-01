# WakeCast.fi

Wakeboarding weather observations and forecasts.

<br>

The first web version will be published at https://wakecast.fi during the first two weeks of December 2026.

The full version is planned for release before the 2027 wakeboarding season.

<br>
<br>

## Local setup for testing current version before publishing

The commands below are intended for macOS or Linux.

### Prerequisites

- Node.js and npm
- Python — development has used Python 3.14
- PostgreSQL running locally, with a user allowed to create databases
- Git
- An internet connection for weather data

<br>

### 1. Download the project

```bash
git clone https://github.com/pyrypiironen/WakeCast.git
cd WakeCast
```

<br>

### 2. Install backend dependencies

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

<br>

### 3. Configure the database

Create a local development database, replacing `YOUR_POSTGRES_USER` with your PostgreSQL username:

```bash
createdb -h localhost -U YOUR_POSTGRES_USER wakecast
```

Copy the backend environment template:

```bash
cp .env.example .env
```

Edit `backend/.env` and configure the connection:

```dotenv
DATABASE_URL=postgresql+psycopg://YOUR_POSTGRES_USER@localhost/wakecast
TEST_DATABASE_URL=postgresql+psycopg://YOUR_POSTGRES_USER@localhost/wakecast_test
WEATHER_REFRESH_API_KEY=
```

If PostgreSQL requires a password, use this connection format:

```dotenv
DATABASE_URL=postgresql+psycopg://YOUR_POSTGRES_USER:YOUR_PASSWORD@localhost/wakecast
```

URL-encode special characters in credentials used in the connection URL.

The `wakecast_test` database is only needed for backend tests and must remain separate from the development database.

Leave `WEATHER_REFRESH_API_KEY` empty to disable the protected manual-refresh endpoint. Automatic weather collection does not require this key.

Do not commit your `.env` file or credentials.

<br>

### 4. Initialize the local database

From `backend/`, with the virtual environment active:

```bash
python -m alembic upgrade head
python -m app.seed
```

These commands create the database schema and populate the park, cable and measurement-station configuration.

<br>

### 5. Start the backend

```bash
python -m uvicorn app.main:app --reload
```

Keep this terminal running.

Check the API:

- Health: http://127.0.0.1:8000/health
- API documentation: http://127.0.0.1:8000/docs

The backend starts weather collection automatically. Allow the initial requests to finish before checking the weather display. Historical data may initially be incomplete.

<br>

### 6. Configure and start the frontend

Open another terminal. From the repository root:

```bash
cd frontend
npm ci
```

Create `frontend/.env.local` containing:

```dotenv
WAKECAST_API_URL=http://127.0.0.1:8000
```

Start the frontend:

```bash
npm run dev
```

Keep both the frontend and backend terminals running.

<br>

<br>

## Open the application

There is no homepage yet. Open the **Laguuni Keilaniemi** page directly:

- English: http://localhost:3000/en/parks/laguuni-keilis
- Finnish: http://localhost:3000/fi/parks/laguuni-keilis

<br>
Missing or delayed provider data is reported in the interface.
