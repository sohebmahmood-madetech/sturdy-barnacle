# sturdy-barnacle — Bookshelf

A small Django app for tracking the books you read — physical, digital (ebook), or audiobook.

## Features

- User accounts: register with a username and password, log in and out. Each user only sees their own books.
  - Passwords are stored as salted PBKDF2-SHA256 hashes (Django's default).
  - Passwords must be more than 8 characters. Very predictable ones are rejected: common
    passwords, ones too close to the username, and ones [zxcvbn](https://github.com/dwolfhub/zxcvbn-python) scores 0.
  - The registration page shows a live strength rating (Very weak → Very strong).
  - Brute-force protection ([django-axes](https://django-axes.readthedocs.io/)): after 5 failed
    logins from one IP address, logins from that IP are blocked for 15 minutes. Clear lockouts
    early with `uv run python manage.py axes_reset` (or `axes_reset_ip <ip>`); attempts are
    also visible in the admin.
- Full CRUD for books (title, author, format, narrator, dates, notes)
- Rate books out of 10
- Statuses: Want to read → Reading ⇄ Paused → Finished / Did not finish (DNF)
- One-click **Start / Pause / Resume / Finish / DNF** buttons (start and finish/DNF dates fill in automatically)
- Search by title/author, filter by status and format
- Django admin at `/admin/`

## Requirements

- [uv](https://docs.astral.sh/uv/)
- Docker (for the dev database and for tests)

## Running

```sh
uv sync
docker compose up -d --wait        # PostgreSQL 18 on localhost:5432
uv run python manage.py migrate
uv run python manage.py runserver
```

Then open http://127.0.0.1:8000/. (`uv run sturdy-barnacle <command>` works the same as `manage.py`.)

To use the admin, create a user with `uv run python manage.py createsuperuser`.

Database settings come from `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`,
`POSTGRES_HOST` and `POSTGRES_PORT`; the defaults match `compose.yaml`. If port 5432 is
taken, run e.g. `POSTGRES_PORT=5433 docker compose up -d` and export the same variable
for Django.

Stop the database with `docker compose down` (add `-v` to wipe its data).

## Tests

```sh
uv run python manage.py test sturdy_barnacle
```

Tests don't use the compose database: the custom runner
(`src/sturdy_barnacle/test_runner.py`) starts a throwaway PostgreSQL container with
[Testcontainers](https://testcontainers.com/?language=python) and removes it afterwards.
Docker must be running.
