# Async Task Queue Engine

![CI](https://github.com/sema-agbektas/async-task-queue-engine/actions/workflows/ci.yml/badge.svg)

A background task processing backend built with FastAPI, PostgreSQL and Redis. The API accepts tasks instantly and workers process them in the background. The focus of the project is **reliability**: what happens when requests are repeated, workers crash, tasks fail, or two workers reach for the same task at the same time.

**Live demo:** http://16.192.173.33/docs (deployed on AWS EC2, see [Deployment](#deployment))

> The demo runs over plain HTTP. Use only throwaway test credentials when trying it.

## Reliability features

| Problem | Solution |
|---|---|
| A client retries the same request and creates duplicate tasks | **Idempotency keys**: every `POST /tasks/` requires an `Idempotency-Key` header, stored with a `UNIQUE` constraint. A repeated key returns the original task instead of creating a new one. |
| A task fails temporarily | **Retries with exponential backoff** (2s, 4s, 8s) using a Redis sorted set as a delayed queue. |
| A task keeps failing | After 3 retries it moves to a **dead-letter queue** for inspection instead of retrying forever. |
| Two workers pick up the same task | **Atomic claim**: `UPDATE ... WHERE status IN ('pending','retrying')` plus a row-count check. Only one worker can win. Verified under load with 3 workers: 1,000 tasks, 1,000 completions, 0 duplicates. |
| A user cancels a task while it is running | The worker writes the final status with a conditional update (`WHERE status = 'running'`), so a cancellation is never overwritten. |
| A worker crashes mid-task and the task stays `running` forever | A **recovery loop** finds tasks stuck in `running` longer than a timeout and requeues them (or dead-letters them if retries are exhausted). |

## Observability

- **Structured JSON logs.** Every log line carries `request_id`, `task_id` and `worker_id` automatically (via `contextvars`), so a single HTTP request can be traced from the API to the worker that processed it. Failures include the full traceback.
- **Prometheus metrics.** Counters for created, completed, retried and dead-lettered tasks, a histogram of task duration, and a gauge for queue depth. The API exposes `/metrics/`, each worker exposes its own metrics endpoint, and Prometheus discovers worker replicas through DNS service discovery.

## Load testing and scaling

Measured with [`scripts/load_test.py`](scripts/load_test.py) and Prometheus:

| | 1 worker | 3 workers |
|---|---|---|
| Throughput | 30 tasks/min | 90 tasks/min |
| 1,000 tasks drained in | ~34 min | ~11 min |
| Tasks processed twice | – | 0 |

The API accepted 1,000 tasks in about 4 seconds, so the worker was the bottleneck; scaling workers horizontally scaled throughput linearly. Full write-up: [docs/scaling-case-study.md](docs/scaling-case-study.md). Raw results: [docs/load-test.md](docs/load-test.md).

## Architecture

```
Client ──HTTP──► FastAPI ──► Use cases ──► PostgreSQL (source of truth)
                                   │
                                   └──► Redis queue ──► Worker(s) ──► PostgreSQL
```

The code follows Clean Architecture:

```
src/
├── domain/          # Entities, enums, exceptions (no framework code)
├── application/     # Use cases and repository interfaces
├── infrastructure/  # PostgreSQL repositories, logging, metrics
├── api/             # FastAPI routes and middleware
└── worker.py        # Background worker
```

## Tech stack

Python 3.11 · FastAPI · PostgreSQL 15 · SQLAlchemy (async) · Alembic · Redis 7 · Docker Compose · Prometheus · pytest · Ruff · GitHub Actions · AWS EC2

## API

All `/tasks` endpoints require a JWT bearer token.

| Method | Endpoint | Description |
|---|---|---|
| POST | `/auth/register` | Register a user |
| POST | `/auth/login` | Log in, returns a JWT |
| POST | `/tasks/` | Create a task (requires `Idempotency-Key` header) |
| GET | `/tasks/` | List your tasks (`limit`, `offset`) |
| GET | `/tasks/{task_id}` | Get one of your tasks |
| DELETE | `/tasks/{task_id}` | Cancel one of your tasks |

Users can only see and cancel their own tasks.

## Running locally

Requirements: Docker Desktop.

```bash
git clone https://github.com/sema-agbektas/async-task-queue-engine.git
cd async-task-queue-engine

cp .env.example .env
# Fill in .env. The database values must match docker-compose.yml
# (POSTGRES_USER=taskuser, POSTGRES_PASSWORD=taskpass, POSTGRES_DB=taskengine,
#  POSTGRES_HOST=db, POSTGRES_PORT=5432, REDIS_URL=redis://redis:6379/0)
# and SECRET_KEY should be a long random string.

docker compose up -d --build
docker compose exec api alembic upgrade head
```

API docs: http://localhost:8000/docs · Prometheus: http://localhost:9090

### Tests

The integration tests use a separate `test_db` database:

```bash
docker compose exec db psql -U taskuser -d taskengine -c "CREATE DATABASE test_db;"
docker compose exec -e POSTGRES_DB=test_db api alembic upgrade head
docker compose exec api pytest
```

## CI/CD

- **CI (GitHub Actions):** every push and pull request runs `lint → test → build`: Ruff, the full pytest suite against a real PostgreSQL service, and a Docker image build. Branch protection requires all three to pass before merging into `main`.
- **CD (pull-based):** a cron job on the server runs [`scripts/deploy.sh`](scripts/deploy.sh) every minute. When `main` has a new commit, the script checks through the GitHub API that every CI check on that commit has passed, then pulls and restarts the services with `docker-compose.prod.yml`. The server accepts no inbound connections for deployment, and a commit with failing checks is never deployed. `flock` prevents overlapping deploys.

## Deployment

A single AWS EC2 instance (t3.small, Ubuntu) runs the whole stack with Docker Compose. The security group allows HTTP from anywhere and SSH only from the maintainer's IP. PostgreSQL, Redis and Prometheus are not exposed to the internet.

## Known limitations

I chose to keep the scope small and to list the gaps honestly:

- **No HTTPS.** The demo serves plain HTTP; a domain name and TLS certificate would be needed.
- **Single server.** One EC2 instance is a single point of failure, and PostgreSQL runs in a container on the same host without automated backups. A managed database (e.g. RDS) would be the next step.
- **Development database credentials.** The PostgreSQL password is a fixed value in `docker-compose.yml`. It is not reachable from the internet, but it should come from the environment instead.
- **No rate limiting.** The concurrency limit in the load test was client-side; the API itself does not limit request rates.
- **Not atomic across PostgreSQL and Redis.** A task is saved to PostgreSQL and then pushed to Redis. If the push fails, the task stays `pending` without being queued. The outbox pattern would fix this.
- **Timeout-based crash recovery.** A task running longer than the recovery timeout (5 minutes) could be picked up a second time. Worker heartbeats would fix this.
- **Cancellation does not interrupt running work.** It only prevents the final status from overwriting the cancellation.
- **Retry timing is approximate.** Delayed retries are checked once per worker loop, so a retry can start up to ~5 seconds late.
- **Simulated work.** Task processing is a placeholder (`sleep`); real task handlers would also need to be idempotent.
- **Deploys restart the API**, so there is a short downtime and no automatic rollback.
