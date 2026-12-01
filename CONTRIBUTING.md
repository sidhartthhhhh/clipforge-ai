# Contributing

Read AGENTS.md and docs/architecture/decisions. Use `make setup`, then `make check`.
`make native-services`, `uv run python manage.py migrate`, and `make integration` exercise
real PostgreSQL/Redis. `make up` then `make smoke` verifies actual worker/Beat behavior.
Keep commits focused and conventional. Include test evidence and limitations in reviews.
Do not commit .env, footage, models, tokens or generated reports. Run make security and
review scanner output. Never suppress an advisory without a documented reviewed exception.
