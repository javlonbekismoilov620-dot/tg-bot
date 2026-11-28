"""Boshqaruv buyruqlari.

    python -m marifa.cli import-catalog [FAYL] [--update]
    python -m marifa.cli import-quiz [FAYL] [--update]

FAYL ko‘rsatilmasa — paket ichidagi boshlang‘ich katalog (`marifa/data/catalog_seed.json`).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from pydantic import ValidationError

from marifa.config import get_settings
from marifa.db.session import create_engine, create_sessionmaker
from marifa.services.catalog_import import CatalogImportError, import_catalog, load_catalog_file

DEFAULT_CATALOG = Path(__file__).parent / "data" / "catalog_seed.json"
DEFAULT_QUIZ = Path(__file__).parent / "data" / "quiz_seed.json"


async def _import_catalog(path: Path, update: bool) -> int:
    try:
        catalog = load_catalog_file(path)
    except (OSError, ValueError, ValidationError) as exc:
        print(f"❌ Faylni o‘qib bo‘lmadi: {exc}", file=sys.stderr)
        return 1

    settings = get_settings()
    engine = create_engine(settings.database_url)
    try:
        async with create_sessionmaker(engine)() as session:
            try:
                report = await import_catalog(session, catalog, update=update)
            except CatalogImportError as exc:
                await session.rollback()
                print(f"❌ Import bekor qilindi: {exc}", file=sys.stderr)
                return 1
            await session.commit()
    finally:
        await engine.dispose()

    print(
        "✅ Katalog importi yakunlandi\n"
        f"   Mualliflar: +{report.authors_created} yangi, {report.authors_updated} yangilandi\n"
        f"   Nashriyotlar: +{report.publishers_created} yangi\n"
        f"   Kitoblar: +{report.books_created} yangi, {report.books_updated} yangilandi, "
        f"{report.books_skipped} o‘zgarishsiz"
    )
    return 0


async def _import_quiz(data: dict, update: bool) -> int:  # type: ignore[type-arg]
    from marifa.services import quiz

    engine = create_engine(get_settings().database_url)
    try:
        async with create_sessionmaker(engine)() as session:
            created = await quiz.import_questions(session, data, update=update)
            await session.commit()
    finally:
        await engine.dispose()
    print(f"✅ Viktorina savollari: +{created} yangi")
    return 0


#: Mini App TypeScript turlari shu fayldan yasaladi (`npm run gen:api`).
DEFAULT_OPENAPI = Path(__file__).resolve().parents[3] / "miniapp" / "openapi.json"


def openapi_spec() -> dict:  # type: ignore[type-arg]
    """API sxemasi (Mini App bilan shartnoma). Maxfiy sozlamalar kerak emas — vaqtinchalik qiymatlar."""
    from marifa.api.app import create_app
    from marifa.config import Settings

    settings = Settings(
        bot_token="0:openapi-export",  # type: ignore[arg-type]  # noqa: S106 — soxta, tarmoqqa chiqmaydi
        secret_key="openapi-export-" + "x" * 32,  # type: ignore[arg-type]
        app_name="MARIFA",
        ai_provider="none",
        miniapp_dir=None,
    )
    spec = create_app(settings).openapi()
    spec["info"].pop("version", None)  # versiya o‘zgarishi shartnomani o‘zgartirmaydi
    return spec


def dump_openapi(spec: dict) -> str:  # type: ignore[type-arg]
    return json.dumps(spec, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="marifa", description="MARIFA boshqaruv buyruqlari")
    commands = parser.add_subparsers(dest="command", required=True)

    catalog = commands.add_parser("import-catalog", help="Katalogni JSON fayldan import qilish")
    catalog.add_argument("path", nargs="?", type=Path, default=DEFAULT_CATALOG)
    catalog.add_argument(
        "--update", action="store_true", help="Mavjud yozuvlarni fayldagi qiymatlar bilan yangilash"
    )

    quiz_parser = commands.add_parser("import-quiz", help="Viktorina savollarini import qilish")
    quiz_parser.add_argument("path", nargs="?", type=Path, default=DEFAULT_QUIZ)
    quiz_parser.add_argument("--update", action="store_true")

    openapi = commands.add_parser("export-openapi", help="API sxemasini Mini App uchun yozish")
    openapi.add_argument("path", nargs="?", type=Path, default=DEFAULT_OPENAPI)

    args = parser.parse_args(argv)
    if args.command == "export-openapi":
        args.path.write_text(dump_openapi(openapi_spec()), encoding="utf-8")
        print(f"✅ {args.path}")
        return 0
    if args.command == "import-catalog":
        return asyncio.run(_import_catalog(args.path, args.update))
    if args.command == "import-quiz":
        try:
            data = json.loads(args.path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            print(f"❌ Faylni o‘qib bo‘lmadi: {exc}", file=sys.stderr)
            return 1
        return asyncio.run(_import_quiz(data, args.update))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
