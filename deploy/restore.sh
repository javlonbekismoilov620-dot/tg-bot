#!/bin/sh
# Zaxira nusxadan tiklash. DIQQAT: joriy bazadagi ma’lumotlar nusxadagi holatga almashtiriladi.
# Foydalanish: CONFIRM=yes restore.sh /backups/marifa-YYYYMMDD-HHMMSS.dump
# Muhit: PGHOST, PGUSER, PGPASSWORD, PGDATABASE.
set -eu

FILE="${1:-}"
if [ -z "$FILE" ] || [ ! -f "$FILE" ]; then
	echo "Foydalanish: CONFIRM=yes $0 /backups/marifa-....dump" >&2
	exit 2
fi
if [ "${CONFIRM:-}" != "yes" ]; then
	echo "❗ Tiklash joriy ma’lumotlarni almashtiradi. Davom etish uchun CONFIRM=yes bering." >&2
	exit 3
fi

pg_restore --list "$FILE" > /dev/null
pg_restore --clean --if-exists --no-owner --no-privileges --single-transaction --dbname="$PGDATABASE" "$FILE"
echo "✅ Tiklandi: $FILE → $PGDATABASE"
