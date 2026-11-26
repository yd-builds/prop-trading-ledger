# Prop Trading & Session Ledger API

A REST API built with FastAPI and PostgreSQL. Users can register, log in, record trading sessions, and view a summary of their performance.

Built as a learning project with AI guidance.

## Features
- Registration and login with Argon2 password hashing and JWT access tokens
- Each user can only see their own trading sessions
- Money values stored as exact decimals (PostgreSQL NUMERIC, Python Decimal)
- Parameterized SQL throughout
- 15 automated tests

## Setup

1. Install [uv](https://docs.astral.sh/uv/) and PostgreSQL.
2. Install dependencies:
   ```
   uv sync
   ```
3. Create the database:
   ```
   createdb prop_trading_ledger
   ```
4. Create your config file and fill in real values:
   ```
   cp .env.example .env
   ```
   - `DATABASE_URL`: your Postgres address
   - `JWT_SECRET_KEY`: generate with `uv run python -c "import secrets; print(secrets.token_hex(32))"`
   - `JWT_ALGORITHM`: `HS256`
   - `ACCESS_TOKEN_EXPIRE_MINUTES`: `60`

Tables are created automatically when the app starts.

## Run
```
uv run fastapi dev api.py
```
Interactive docs: http://127.0.0.1:8000/docs

## Test
```
uv run pytest test_api.py
```
Note: the tests use your configured database and delete users whose names start with `test_`.

## Endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| POST | /auth/register | No | Create an account (201, 409 if username taken) |
| POST | /auth/login | No | Get a JWT (401 on bad credentials) |
| POST | /sessions | Yes | Record a trading session (201) |
| GET | /sessions | Yes | List your sessions |
| GET | /sessions/{id} | Yes | Get one session (404 if missing or not yours) |
| GET | /summary/net-pnl | Yes | Total P&L, session count, win rate % |

## Known limitations
- A deleted user's token stays valid until it expires.
- Login timing differs slightly for unknown usernames.
- Usernames are case-sensitive (`Alice` and `alice` are different users).