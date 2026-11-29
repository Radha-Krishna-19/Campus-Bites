# Campus Bites

Pre-order from your organisation's canteens, skip the queue, collect with a code.
It started at Amrita Vishwa Vidyapeetham with the **Sopanam**, **MBA** and **Samudra**
canteens, and is built so any college or office can run its own copy.

**UI demo:** https://radha-krishna-19.github.io/Campus-Bites/

> **Status.** The demo is the *original* interface running on a fake in-browser backend
> (`frontend/src/utils/demoBackend.js`). The real backend below is new and tested, and the
> interface is being rebuilt on top of it. It is not deployed yet.

The first version was a three-person college project.

## The backend

FastAPI, MongoDB (transactions), Socket.IO. What it guarantees, each with tests against a real database:

| Promise | How |
|---|---|
| The last dosa is sold once, a slot never overfills | one atomic "take N if N are left" counter |
| A double-tap never orders twice | idempotency key + unique index + transaction |
| Nobody sets their own price | the request can't contain one |
| Crew can't touch another canteen | checked on the server, answered with 404 |
| Signing out works at once, even for a copied token | the session is checked on every request |
| A pickup code can't be guessed | 5 attempts, claimed before they are compared |

`backend/scripts/mutate.py` breaks 23 protections one by one and checks that a test fails each time.
Rules and security decisions: [SPEC.md](SPEC.md).

```
backend/app/
  core/       settings, database, security, counters, middleware, roles
  services/   the rules: accounts, sessions, catalog, checkout, orders, reports, realtime
  routers/    HTTP in, HTTP out
  schemas.py  every request body
```

## Run the backend

Python 3.11+ and MongoDB 8 as a replica set. `scripts/local_db.py` starts one if `mongod` is
installed or placed in `backend/.tools/`.

```powershell
cd backend
python -m venv ..\.venv
..\.venv\Scripts\activate
pip install -r requirements-dev.txt
copy .env.example .env        # then fill in SECRET_KEY
python scripts/local_db.py    # in its own terminal
python -m app.cli seed        # demo canteens and accounts (never in production)
uvicorn app.main:create --factory --reload
```

API docs: http://127.0.0.1:8000/api/docs (development only).
A real installation starts with `python -m app.cli create-admin you@college.edu`.

```powershell
pytest                        # tests (start their own database)
ruff check .                  # lint
python -m scripts.smoke       # the real server, one real order, start to finish
```

## Run the old interface (demo mode)

```powershell
cd frontend
yarn install
yarn start
```
