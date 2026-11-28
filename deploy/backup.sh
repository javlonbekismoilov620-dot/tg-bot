#!/bin/sh
# PostgreSQL zaxira nusxasi (pg_dump, custom format) va eski nusxalarni tozalash.
# Muhit: PGHOST, PGUSER, PGPASSWORD, PGDATABASE, BACKUP_DIR (standart /backups),
#        BACKUP_RETENTION_DAYS (standart 14).
set -eu

DIR="${BACKUP_DIR:-/backups}"
KEEP="${BACKUP_RETENTION_DAYS:-14}"
STAMP="$(date -u +%Y%m%d-%H%M%S)"
FILE="$DIR/marifa-$STAMP.dump"

mkdir -p "$DIR"
# Avval vaqtinchalik faylga — yarim yozilgan nusxa hech qachon “tayyor” ko‘rinmaydi.
pg_dump --format=custom --no-owner --no-privileges --file="$FILE.partial"
mv "$FILE.partial" "$FILE"
# Nusxa o‘qiladiganligini tekshiramiz (buzilgan fayl qolmasin).
pg_restore --list "$FILE" > /dev/null

find "$DIR" -name 'marifa-*.dump' -type f -mtime +"$KEEP" -delete
echo "✅ Zaxira nusxa: $FILE ($(du -h "$FILE" | cut -f1)); $KEEP kundan eskilari o‘chirildi"
