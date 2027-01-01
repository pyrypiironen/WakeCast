# [WakeCast.fi](https://wakecast.fi/)

Local weather and forecasts for Finnish wake parks. WakeCast helps riders decide when and where to ride by putting wind speed, gusts, air and water temperatures, and rain in one place. The mobile-friendly site is available in English and Finnish and includes a fullscreen mode for the daily forecast chart.

This is the first public release. WakeCast currently covers four Finnish wake parks. Planned additions include more wake parks, a wind direction visualizer, and lake water temperature data.

<br>

## What I built

I built WakeCast as a personal full-stack project, from collecting weather data and designing the database to building the charts and deploying the site. WakeCast brings weather observations and forecasts together while clearly showing which values were measured and which are predicted. In the daily chart, riders can choose which weather variables to display and switch to a full-screen view designed for phones.

The backend uses forecasts from the Finnish Meteorological Institute (FMI) where available and fills gaps and extends the forecast with ECMWF data from Open-Meteo. FMI also provides weather observations, and WakeCast uses UiRaS to provide water temperature readings where available. The site shows where the data came from and how fresh it is.

I deployed WakeCast on an Ubuntu server at Hetzner. Caddy handles HTTPS, and systemd runs the frontend and backend. I use a single backend worker so only one scheduler runs the weather updates.

<br>

## Technology stack

| Area | Technologies |
| --- | --- |
| Frontend | TypeScript, JavaScript, React, Next.js, CSS Modules |
| Backend | Python, FastAPI, SQLAlchemy, APScheduler |
| Database | PostgreSQL, SQL, Alembic |
| Testing | pytest, Node.js test runner |
| Deployment | Hetzner, Ubuntu Linux, Caddy, systemd |

<br>

## Run locally

You’ll need Python 3.14, Node.js 24 with npm, and a running PostgreSQL instance.

1. From the repository root, create a local PostgreSQL database named `wakecast`. Then set up the backend:

   ```bash
   cd backend
   python3.14 -m venv .venv
   source .venv/bin/activate
   python -m pip install -r requirements.txt
   cp .env.example .env
   ```

   Edit `backend/.env` and set `DATABASE_URL` to your local PostgreSQL connection. Leave `WEATHER_REFRESH_API_KEY` empty unless you need the manual refresh endpoint. Then run:

   ```bash
   python -m alembic upgrade head
   python -m app.seed
   python -m uvicorn app.main:app --reload
   ```

2. In a second terminal, from the repository root:

   ```bash
   cd frontend
   npm ci
   printf '%s\n' 'WAKECAST_API_URL=http://127.0.0.1:8000' > .env.local
   npm run dev
   ```

Open [the local homepage](http://localhost:3000/en) or [the API docs](http://127.0.0.1:8000/docs). The first weather refresh can take a moment, and a new database may have limited observation history.

## Run tests

- **Backend:** In `backend/`, install `requirements-dev.txt` in the virtual environment, create a separate PostgreSQL database named `wakecast_test`, and set `TEST_DATABASE_URL` in `.env`. Run `python -m pytest -v -ra`.
- **Frontend:** In `frontend/`, run `npm test`. Use `npm run build` to check the production build.
