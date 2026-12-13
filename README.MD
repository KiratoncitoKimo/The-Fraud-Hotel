# The Fraud Hotel

Hotel management app with a React and TypeScript frontend, a Flask API, and a SQLite database. This repository is intended for local development and testing.

## Project layout

```text
api/
  endpoints/    Flask routes grouped by feature
  database/     SQLite connection and data operations
  structures/   Data structures used by the API
  tests/        Python API and database tests
  app.py        Flask application factory
  main.py       Local development entry point
  auth.py       Token and admin authorization helpers
  config.py     API and database configuration
  validation.py Shared input parsing
frontend/       React application
index.html      Standalone API test page
script.js       Standalone test page behavior
```

## Requirements

- Python 3.10+
- Node.js and npm

## Run locally

Open two terminals from the repository root.

### 1. Start the API

Install backend dependencies once:

```bash
python -m pip install -r api/requirements.txt
```

Start the development server from the repository root:

```bash
python -m api.main
```

The API runs at `http://127.0.0.1:5001` with Flask debug mode enabled. Do not run `api/main.py` directly.
On macOS/Linux, `sh start-backend.sh` creates a virtual environment, installs dependencies, and starts the API.

### 2. Start the frontend

```bash
cd frontend
npm install
npm run dev
```

Vite prints the frontend URL, usually `http://localhost:5173`. The frontend connects to `http://127.0.0.1:5001` by default. Set `VITE_API_BASE_URL` to use a different API address.

You can also open the root `index.html` page to manually try API requests while the backend is running.

## Access rules

Guests can browse rooms and create reservations without logging in. Admin login is required to manage rooms, accounts, employees, and reservations. Reservation listing and deletion are admin-only.

After login, send the returned token with protected requests:

```http
Authorization: <token>
```

## Useful commands

Run from the repository root:

```bash
# Frontend checks
npm run build --prefix frontend
npm run lint --prefix frontend

# Python tests
python -m unittest discover -s api/tests -p 'test_*.py' -v
```

Tests use temporary databases and do not modify the local hotel database.

## Configuration

- `PORT`: API port (default `5001`)
- `HOTEL_DATABASE_PATH`: SQLite database path (default `api/database.db`)
- `VITE_API_BASE_URL`: frontend API URL (default `http://127.0.0.1:5001`)
