# Bookstore API

A small Flask REST API (books + users with JWT auth) built to show juniors how a
practice script differs from a production-style application.

Read this file first, then [docs/practice-vs-production.md](docs/practice-vs-production.md).
To build something new, follow [docs/adding-a-feature.md](docs/adding-a-feature.md) (Product example).

## How a request flows

```
 Client
   │  HTTP + "Authorization: Bearer <JWT>"
   ▼
┌──────────────────────────────────────────────────────────┐
│ api/           routes: auth check, call DTO and service  │◄── schemas/ (DTO validation)
├──────────────────────────────────────────────────────────┤
│ services/      business rules (no Flask, no SQL)         │◄── security.py (hash, JWT)
├──────────────────────────────────────────────────────────┤
│ repositories/  SQL only                                  │◄── db/pool.py
└──────────────────────────────────────────────────────────┘
   │                                    errors.py turns any raised
   ▼                                    error into one JSON format
 PostgreSQL
```

Each layer calls only the one below it. `container.py` wires them together.

## Project structure

```
bookstore-api/
├── app/
│   ├── __init__.py          # create_app(): application factory
│   ├── config.py            # settings from environment / .env
│   ├── container.py         # dependency wiring
│   ├── models.py            # domain objects (Book, User)
│   ├── errors.py            # domain errors and global handlers
│   ├── security.py          # password hashing, JWT
│   ├── logging_setup.py     # request log with request id
│   ├── api/                 # routes (Flask blueprints)
│   │   ├── auth.py
│   │   ├── books.py
│   │   ├── health.py
│   │   └── helpers.py       # @jwt_required
│   ├── schemas/             # request / response DTOs (pydantic)
│   ├── services/            # business logic
│   ├── repositories/        # base.py = interfaces, *_repository.py = SQL
│   └── db/                  # connection pool, migration runner
├── migrations/001_init.sql  # database schema
├── tests/                   # run without a database
├── scripts/init_env.py      # creates .env with a random secret
├── docs/
├── wsgi.py                  # entry point
├── rest.http                # ready-made requests (VS Code REST Client)
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

## Run with Docker (easiest)

Needs Docker with Compose.

```bash
python3 scripts/init_env.py       # creates .env (once)
docker compose up --build
```

No Python on your machine? `cp .env.example .env` and set `JWT_SECRET_KEY` to any
random string of 32+ characters.

The API is at `http://127.0.0.1:8000`. Compose starts PostgreSQL, runs the
migrations, then starts the API under gunicorn.

If port 5432 or 8000 is busy (for example an old `pg` container), change
`DB_PORT` or `API_PORT` in `.env`.

```bash
docker compose down        # stop, keep data
docker compose down -v     # stop and delete data
```

## Run on your machine

Needs Python 3.10+ and PostgreSQL. Commands are for macOS/Linux.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python scripts/init_env.py
docker compose up -d db                     # or point DATABASE_URL at your own PostgreSQL
python -m app.db.migrate
flask --app wsgi run --debug --port 8000    # development server
```

If you change `DB_PORT`, change the port in `DATABASE_URL` too.

## Test

```bash
pip install -r requirements-dev.txt
pytest
```

## API

| Method | Path                    | Auth | Purpose                      |
|--------|-------------------------|------|------------------------------|
| POST   | `/api/v1/auth/register` | no   | create a user                |
| POST   | `/api/v1/auth/login`    | no   | get an access token          |
| GET    | `/api/v1/auth/me`       | yes  | who am I                     |
| GET    | `/api/v1/books`         | no   | list (`?limit=20&offset=0`)  |
| GET    | `/api/v1/books/{id}`    | no   | read one                     |
| POST   | `/api/v1/books`         | yes  | create                       |
| PUT    | `/api/v1/books/{id}`    | yes  | replace                      |
| DELETE | `/api/v1/books/{id}`    | yes  | delete                       |
| GET    | `/health/live`          | no   | process is up                |
| GET    | `/health/ready`         | no   | database is reachable        |

### Try it

In VS Code, open `rest.http` with the REST Client extension. Or use curl:

```bash
BASE=http://127.0.0.1:8000/api/v1

curl -i -X POST $BASE/auth/register -H "Content-Type: application/json" \
  -d '{"username": "alice", "password": "s3cret-pass"}'

curl -s -X POST $BASE/auth/login -H "Content-Type: application/json" \
  -d '{"username": "alice", "password": "s3cret-pass"}'

TOKEN=paste_access_token_here

curl -i $BASE/auth/me -H "Authorization: Bearer $TOKEN"

curl -i -X POST $BASE/books -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"book_name": "clean code", "price": 29.90, "genre": "tech", "author": "robert martin"}'

curl -i $BASE/books
curl -i $BASE/books/1

curl -i -X PUT $BASE/books/1 -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"book_name": "clean code", "price": 25.00, "genre": "tech", "author": "robert martin"}'

curl -i -X DELETE $BASE/books/1 -H "Authorization: Bearer $TOKEN"
```

## Errors

Every error has the same shape:

```json
{"error": {"code": "book_not_found", "message": "book not found"}}
```

Status codes: 400 invalid input, 401 not authenticated, 404 not found,
409 duplicate, 500 server error (details are only in the log).
