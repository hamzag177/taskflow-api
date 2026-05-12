# TaskFlow

A full-stack task management application with a REST API backend and a clean vanilla-JS frontend. Built to demonstrate end-to-end web development skills: authentication, persistent storage, RESTful design, and a responsive UI.

## Features

- **JWT authentication** — register, log in, and stay signed in across sessions
- **Per-user task isolation** — each user only sees their own tasks
- **Full CRUD** for tasks with priority (low / medium / high) and status (pending / in progress / completed)
- **Filtering** by status and priority via query parameters
- **Stats endpoint** — completion rate and breakdowns by status and priority
- **18 automated tests** covering auth, CRUD, validation, and security boundaries
- **Responsive frontend** that works on desktop and mobile

## Tech Stack

| Layer | Technology |
|-------|------------|
| Backend | Python, Flask, Flask-JWT-Extended, Flask-SQLAlchemy |
| Database | SQLite (easy swap to PostgreSQL via `DATABASE_URL`) |
| Frontend | HTML, CSS, vanilla JavaScript (no framework) |
| Testing | pytest |

## Quick Start

```bash
# Clone and enter
git clone https://github.com/hamzag177/taskflow-api.git
cd taskflow-api

# Set up virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run the app
python app.py
```

Open <http://localhost:5000> in your browser. Register an account and start adding tasks.

## Running Tests

```bash
pytest -v
```

All 18 tests should pass in under a second.

## API Reference

All `/api/tasks/*` endpoints require an `Authorization: Bearer <token>` header.

### Authentication

| Method | Endpoint | Body |
|--------|----------|------|
| POST | `/api/auth/register` | `{ "username", "email", "password" }` |
| POST | `/api/auth/login` | `{ "username", "password" }` |

Both return `{ "token": "...", "user": {...} }`.

### Tasks

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/tasks` | List user's tasks (filter with `?status=` or `?priority=`) |
| POST | `/api/tasks` | Create a task |
| GET | `/api/tasks/<id>` | Get one task |
| PATCH | `/api/tasks/<id>` | Update a task |
| DELETE | `/api/tasks/<id>` | Delete a task |
| GET | `/api/tasks/stats` | Get completion stats |

### Example

```bash
# Register
curl -X POST http://localhost:5000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","email":"alice@example.com","password":"secret123"}'

# Create a task (using token from above)
curl -X POST http://localhost:5000/api/tasks \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"Ship TaskFlow","priority":"high"}'
```

## Project Structure

```
taskflow-api/
├── app.py                    # Flask application factory & entry point
├── taskflow/
│   ├── config.py             # Configuration classes
│   ├── database.py           # SQLAlchemy models (User, Task)
│   └── routes/
│       ├── auth.py           # Registration and login
│       └── tasks.py          # Task CRUD and stats
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── app.js
├── tests/
│   └── test_api.py           # 18 pytest tests
└── requirements.txt
```

## Design Notes

- **Application factory pattern** keeps the app modular and test-friendly. `create_app()` accepts a config class so tests use an in-memory SQLite database.
- **Blueprints** separate auth and task concerns for cleaner routing.
- **Passwords are hashed** with Werkzeug's `generate_password_hash` (PBKDF2-SHA256).
- **JWT identity is the user ID**, scoping all task queries to the authenticated user — preventing cross-user data leaks (covered by a test).

## Future Improvements

- Move from SQLite to PostgreSQL for production
- Add task categories / tags and full-text search
- Add email-based password reset
- Containerize with Docker for deployment

---

Built by **Hamza Guled** as part of an independent portfolio.
