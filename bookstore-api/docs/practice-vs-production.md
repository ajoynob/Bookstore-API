# Practice code vs production code

The original practice code was two single-file apps (`book.py`, `user_auth.py`).
They work, and they are a fine way to learn. This is what changes when other
people depend on the service.

## Structure

| Practice | Here | Why |
|---|---|---|
| One file per app | Layers: routes, DTOs, services, repositories | A change stays in one place; people can work in parallel |
| Global `app`, table created on import | `create_app()` factory, separate migrations | Importing code must not touch the database; tests can build their own app |
| Routes call SQL functions directly | Route → service → repository interface | Rules can be tested without HTTP or a database |
| Two apps on two ports | One app, two blueprints | Auth can protect the book endpoints |

## Security

| Practice | Here | Why |
|---|---|---|
| Plain-text passwords | Salted slow hash | A leaked database must not leak passwords |
| Token = current timestamp | Signed JWT with expiry | A timestamp can be guessed, so anyone could act as another user |
| Tokens and users in memory | Users in PostgreSQL, stateless JWT | Survives restarts, works with several workers |
| `Authorization: <token>` | `Authorization: Bearer <token>` | The standard scheme |
| `postgres:postgres` in code | `.env` / environment variables | Secrets do not belong in git |
| `str(e)` returned to the client | Field name and reason only | Do not leak input or database internals |
| Anyone can change books | `@jwt_required` on writes | Know who is changing data |

## Correctness and operations

| Practice | Here | Why |
|---|---|---|
| "Is the name taken?" then insert | `UNIQUE` constraint, catch the violation | Two requests at once can both pass the check |
| Duplicate on `PUT` crashes with 500 | 409 | Same rule on create and update |
| Duplicate returns 400 | 409 Conflict | The request is valid; it clashes with existing data |
| `price` as float | `Decimal` and `NUMERIC(10,2)` | `0.1 + 0.2 != 0.3` in floating point |
| New connection per query | Connection pool | Faster, and the number of connections is capped |
| List returns every row | `limit` / `offset` | Tables grow |
| `app.run()` | gunicorn | The built-in server is for development |
| `print(e)` | Request log with request id | You need to trace a failure after it happened |

## Changes a client of the old API will notice

- Paths moved: `/books` → `/api/v1/books`, `/register` → `/api/v1/auth/register`,
  `/login` → `/api/v1/auth/login`, `/status` → `/api/v1/auth/me`.
- `GET /books` returns `{"items": [...], "limit": 20, "offset": 0}`, not a bare array.
- Book writes need a token.
- Passwords need 8+ characters; usernames are 3-50 characters and case-insensitive.
- Unknown JSON fields and prices with more than 2 decimals are rejected.
- Login returns `access_token`, not `token`.
- The schema is new. Do not point this app at the old practice database: the old
  `books` table makes the first migration fail. Use a fresh database.

## Where to add things

For a full new resource with code, see [adding-a-feature.md](adding-a-feature.md).

Example: add a `publisher` field.

1. `migrations/002_add_publisher.sql`
2. `app/models.py`
3. `app/schemas/book.py`
4. `app/repositories/book_repository.py`
5. `tests/`

A new resource (say `orders`) gets its own schema, service, repository and
blueprint, then one line each in `container.py` and `app/api/__init__.py`.

## Deliberately left out

Keep the first version readable. Before a real launch, consider:

- Authorization (roles or ownership): today any registered user can edit any book.
- Refresh tokens and logout/revocation: a token is valid until it expires.
- Rate limiting, especially on login and register.
- HTTPS, normally ended at a reverse proxy or load balancer.
- CORS, if a browser app on another origin will call the API.
- CI pipeline, integration tests against PostgreSQL, pinned dependency lock file.
- A secret manager instead of `.env` in production.
