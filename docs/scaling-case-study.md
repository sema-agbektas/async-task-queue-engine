# Case Study: Finding and Removing the Worker Bottleneck

## Problem
The system accepts tasks through a FastAPI service and processes them with a background worker via a Redis queue. Each task takes about 2 seconds. Under load, the question was: which component limits throughput, and does scaling it out work safely?

## Measurement setup
- **Load generator:** `scripts/load_test.py` sends N task-creation requests with a configurable concurrency limit.
- **API side:** latency percentiles (p50 / p95 / p99) measured by the load script.
- **Worker side:** Prometheus metrics: `tasks_completed_total` (counter), `queue_depth` (gauge), `task_duration_seconds` (histogram).

## Findings with 1 worker
| Tasks | API accept time | API p95 | Worker throughput | Queue drain time |
|---|---|---|---|---|
| 100   | 0.7 s | 393 ms | 30 tasks/min | ~3 min |
| 1,000 | 4.3 s | 112 ms | 30 tasks/min | ~34 min |

The API accepted 1,000 tasks in seconds, but the worker drained them at a constant 30 tasks/min. The queue graph showed a vertical rise and a slow linear decline: **the worker was the bottleneck.** I predicted ~33 minutes for 1,000 tasks before running the test; the measured drain time was ~34 minutes.

## API concurrency test
| Concurrent requests | Throughput | p95 |
|---|---|---|
| 20  | 232 req/s | 112 ms |
| 100 | 205 req/s | 997 ms |
| 300 | 79 req/s  | 5,184 ms |

Beyond capacity, more concurrency only added waiting time and even reduced throughput. Limiting concurrency keeps the API fast.

## Solution: scale workers horizontally
- Ran 3 worker replicas with `docker compose up --scale worker=3`.
- Replaced the worker's fixed host port with `expose` so replicas don't collide.
- Switched Prometheus to DNS service discovery so it scrapes every replica.

## Results with 3 workers
| | 1 worker | 3 workers |
|---|---|---|
| Throughput | 30 tasks/min | **90 tasks/min** |
| 1,000 tasks drained in | ~34 min | **~11 min** |
| Tasks processed twice | - | **0** |

Throughput scaled linearly. Across 1,000 tasks, the total completed count was exactly 1,000: the atomic `claim_task` (`UPDATE ... WHERE status IN (...)` + row count check) prevented duplicate processing under real concurrent load.

## Known limitations
- The load generator ran in the same container as the API and shared its CPU.
- Linear scaling holds while the database and Redis have spare capacity; at higher worker counts the database connection pool would become the next bottleneck.
- Worker counters reset on restart; Prometheus history covers this.
- The concurrency limit in the load test was client-side only. The API itself has no rate limiting or server-side concurrency limit; under uncontrolled load it would slow down and eventually return errors.