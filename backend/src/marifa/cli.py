"""Boshqaruv buyruqlari.

    python -m marifa.cli import-catalog [FAYL] [--update]

FAYL ko‘rsatilmasa — paket ichidagi boshlang‘ich katalog (`marifa/data/catalog_seed.json`).
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

from pydantic import ValidationError

from marifa.config import get_settings
from marifa.db.session import create_engine, create_sessionmaker
from marifa.services.catalog_import import CatalogImportError, import_catalog, load_catalog_file

DEFAULT_CATALOG = Path(__file__).parent / "data" / "catalog_seed.json"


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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="marifa", description="MARIFA boshqaruv buyruqlari")
    commands = parser.add_subparsers(dest="command", required=True)

    catalog = commands.add_parser("import-catalog", help="Katalogni JSON fayldan import qilish")
    catalog.add_argument("path", nargs="?", type=Path, default=DEFAULT_CATALOG)
    catalog.add_argument(
        "--update", action="store_true", help="Mavjud yozuvlarni fayldagi qiymatlar bilan yangilash"
    )

    args = parser.parse_args(argv)
    if args.command == "import-catalog":
        return asyncio.run(_import_catalog(args.path, args.update))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
