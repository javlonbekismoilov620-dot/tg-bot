import uvicorn


def main() -> None:
    uvicorn.run(
        "marifa.api.app:create_app",
        factory=True,
        host="0.0.0.0",  # noqa: S104 — konteyner ichida tinglash uchun
        port=8000,
        proxy_headers=True,
    )


if __name__ == "__main__":
    main()
