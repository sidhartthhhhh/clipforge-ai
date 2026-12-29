#!/bin/sh
# Write a database dump and media archive to a new directory under backups/.
# For production: COMPOSE_FILE=compose.yaml:infrastructure/compose.production.yaml scripts/backup.sh
set -eu
umask 077
target="${1:-backups}/$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$target"
# Database first: media referenced by the dump then exists in the archive unless deleted meanwhile.
docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' > "$target/database.dump"
docker compose exec -T backend tar -C /app/storage --exclude=./temporary --exclude=./.write.lock -cf - . > "$target/media.tar"
docker compose exec -T db pg_restore --list < "$target/database.dump" > /dev/null
tar -tf "$target/media.tar" > /dev/null
echo "Backup written to $target"
