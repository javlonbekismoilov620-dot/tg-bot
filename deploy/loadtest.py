"""Oddiy yuklama testi: ochiq katalog endpointlariga parallel so‘rovlar, kechikish va xatolar.

Foydalanish (backend virtual muhitida, httpx o‘rnatilgan):
    python deploy/loadtest.py https://app.marifa.uz --concurrency 50 --seconds 30

Faqat o‘z serveringizda va yuklama oynasida ishlating. Avtorizatsiya talab qiladigan endpointlar
sinalmaydi (initData faqat Telegram tomonidan imzolanadi).
"""

from __future__ import annotations

import argparse
import asyncio
import secrets
import statistics
import time

import httpx

PATHS = (
    "/health",
    "/api/v1/categories",
    "/api/v1/books?sort=new",
    "/api/v1/books?sort=most_read",
    "/api/v1/books?q=otkan+kunlar",
    "/api/v1/books?q=Достоевский",
    "/api/v1/books?q=kosmos",
    "/api/v1/authors",
)


async def worker(
    client: httpx.AsyncClient, deadline: float, latencies: list[float], errors: list[str]
) -> None:
    book_ids: list[int] = []
    while time.monotonic() < deadline:
        path = secrets.choice(PATHS)
        if book_ids and secrets.randbelow(10) < 3:
            path = f"/api/v1/books/{secrets.choice(book_ids)}"
        started = time.monotonic()
        try:
            response = await client.get(path)
            latencies.append(time.monotonic() - started)
            if response.status_code >= 400:
                errors.append(f"{response.status_code} {path}")
            elif path.startswith("/api/v1/books?"):
                book_ids = [item["id"] for item in response.json()["items"]][:20] or book_ids
        except httpx.HTTPError as exc:
            errors.append(f"{type(exc).__name__} {path}")


def percentile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(len(ordered) * q))]


async def main() -> None:
    parser = argparse.ArgumentParser(description="MARIFA API yuklama testi")
    parser.add_argument("base_url")
    parser.add_argument("--concurrency", type=int, default=20)
    parser.add_argument("--seconds", type=float, default=15)
    args = parser.parse_args()

    latencies: list[float] = []
    errors: list[str] = []
    limits = httpx.Limits(max_connections=args.concurrency)
    async with httpx.AsyncClient(base_url=args.base_url, limits=limits, timeout=15) as client:
        deadline = time.monotonic() + args.seconds
        started = time.monotonic()
        await asyncio.gather(
            *(worker(client, deadline, latencies, errors) for _ in range(args.concurrency))
        )
        elapsed = time.monotonic() - started

    if not latencies:
        print("❌ Birorta ham javob olinmadi")
        return
    print(
        f"So‘rovlar: {len(latencies)} ta, {elapsed:.1f} s, {len(latencies) / elapsed:.0f} so‘rov/s"
    )
    print(
        "Kechikish: "
        f"o‘rtacha {statistics.mean(latencies) * 1000:.0f} ms, "
        f"p50 {percentile(latencies, 0.50) * 1000:.0f} ms, "
        f"p95 {percentile(latencies, 0.95) * 1000:.0f} ms, "
        f"p99 {percentile(latencies, 0.99) * 1000:.0f} ms"
    )
    print(f"Xatolar: {len(errors)} ta" + (f" (masalan: {errors[:3]})" if errors else ""))


if __name__ == "__main__":
    asyncio.run(main())
