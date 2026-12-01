import asyncio
import sys
import time
import uuid

import httpx

API = "http://localhost:8000"
EMAIL, PASSWORD = "test@example.com", "Test12345!"


async def main(n: int, concurrency: int = 20):
    async with httpx.AsyncClient(base_url=API, timeout=30) as client:
        r = await client.post("/auth/login", json={"email": EMAIL, "password": PASSWORD})
        token = r.json()["access_token"]
        auth = {"Authorization": f"Bearer {token}"}

        sem = asyncio.Semaphore(concurrency)
        latencies = []
        errors = 0

        async def send(i):
            nonlocal errors
            async with sem:
                start = time.monotonic()
                resp = await client.post(
                    "/tasks/",
                    json={"title": f"load-{i}", "payload": {}},
                    headers={**auth, "Idempotency-Key": str(uuid.uuid4())},
                )
                latencies.append(time.monotonic() - start)
                if resp.status_code >= 400:
                    errors += 1

        t0 = time.monotonic()
        await asyncio.gather(*(send(i) for i in range(n)))
        total = time.monotonic() - t0

    latencies.sort()
    p = lambda q: latencies[int(q * (len(latencies) - 1))] * 1000
    print(f"{n} istek, {total:.1f} sn, {n / total:.0f} istek/sn, hata: {errors}")
    print(f"gecikme p50={p(0.5):.0f}ms  p95={p(0.95):.0f}ms  p99={p(0.99):.0f}ms")


if __name__ == "__main__":
    asyncio.run(main(int(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 20))