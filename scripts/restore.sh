#!/bin/sh
# Replace the current database with a backup and copy its media back. Destructive.
set -eu
if [ "$#" -ne 2 ] || [ "$2" != "--replace-current-data" ]; then
    echo "Usage: scripts/restore.sh backups/<timestamp> --replace-current-data" >&2
    exit 2
fi
test -s "$1/database.dump"
tar -tf "$1/media.tar" > /dev/null
docker compose stop worker beat
docker compose exec -T db sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --single-transaction' < "$1/database.dump"
docker compose exec -T backend tar -C /app/storage -xf - < "$1/media.tar"
docker compose start worker beat
echo "Restored $1"
