# Launch guide

One server, one team of trusted staff operators. This is not a public multi-tenant service.

## Before you start

- A Linux server with Docker Compose 2.24 or newer, at least 4 GB of memory and enough disk
  for `STORAGE_MAX_BYTES` (10 GiB by default) plus backups.
- A domain whose DNS points at the server, with ports 80 and 443 open. Caddy obtains the TLS
  certificate automatically. Do not expose any other port.

## First launch

```sh
python3 scripts/setup_env.py          # creates .env with random secrets
echo 'DOMAIN=clips.example.com' >> .env
export COMPOSE_FILE=compose.yaml:infrastructure/compose.production.yaml
docker compose up -d --build --wait
docker compose exec backend python manage.py createsuperuser
```

Open `https://<your domain>/`, sign in, then upload and render a short test clip.
Only staff accounts can use the app. Keep `COMPOSE_FILE` set for every later command.

## Upgrades

```sh
scripts/backup.sh
git pull
docker compose build --no-cache --pull backend frontend
docker compose up -d --wait
```

Migrations run before the new version starts. Rebuild at least every 30 days even without code
changes: the scanner cannot see the compiled FFmpeg, so rebuilding is how it gets security fixes.

## Backups

`scripts/backup.sh` writes the database and media to `backups/<timestamp>/`. Run it daily from
cron and copy the result to another machine; backups on the same disk do not survive losing it.
They contain password hashes and footage, so store them privately. `.env` is not included.

`scripts/restore.sh backups/<timestamp> --replace-current-data` replaces the database and copies
media back. Test a restore before relying on it.

## Limits

| Setting | Default |
|---|---|
| Upload size (`MAX_UPLOAD_BYTES`) | 1 GiB |
| Total media (`STORAGE_MAX_BYTES`) | 10 GiB |
| Clip length | 1 to 60 seconds |
| Clips rendered at once | 1 |

To raise the upload limit above 1 GiB, also set `MAX_REQUEST_BYTES` in `.env` to at least
that value plus 1 MiB; the proxy enforces it.
Uploads briefly need twice their size in free disk space.

## Known limitations

- Login throttling needs Redis; sign-in is unavailable while Redis is down.
- Revoking a permission blocks rendering and downloads here. It cannot recall copies that were
  already downloaded or posted.
- There is no monitoring or alerting. Watch `https://<your domain>/api/v1/health/ready/`.
