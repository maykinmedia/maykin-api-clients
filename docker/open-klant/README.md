# Open Klant

[Open Klant](https://github.com/maykinmedia/open-klant) test stack, managed by
`mac-test-services`.

- **Image:** `maykinmedia/open-klant:2.19.2`. The tag is the single source of truth for
  the API version in the recorded cassettes, so it isn't configurable through the
  environment.
- **URL:** http://localhost:8338. On the shared `maykin-api-clients-tests` network:
  `http://open-klant:8000`.
- **API credentials:** `Authorization: Token ba9d233e95e04c4a8a661a27daffe7c9bd019067`
  (`setup_configuration/data.yaml`).
- **Admin login:** `admin` / `admin`.
- **Database:** `openklant` in the shared Postgres cluster (`DB_HOST=postgres`), as the
  `postgres` superuser. Redis is the stack's own `redis` service and isn't shared.

## Services

- `redis`: cache and celery broker.
- `init`: runs the migrations and `setup_configuration` with
  `setup_configuration/data.yaml` (the API token), creates the admin user with
  `../_shared/bootstrap_user.py`, then exits.
- `web`: the API, healthy once `maykin-common health-check` passes.

## Notable settings

- `DB_CONN_MAX_AGE=0` and `DB_POOL_ENABLED=false`: no persistent connections or pools.
  The service manager resets the stack by dropping and re-creating the database, which
  would break kept-open connections.
- `NOTIFICATIONS_DISABLED=true`: there's no Open Notificaties in the test setup.
- `DISABLE_2FA=true`, `OTEL_SDK_DISABLED=true`, and a single uWSGI process with 4
  threads to keep memory use low.

## Starting it by hand

Normally `mac-test-services up open-klant` does this, and it also prepares the database and
the baseline snapshot. The stack needs the shared Postgres cluster (see
`../postgres/README.md`), because compose can't wait for a service in another project:

```bash
docker network create maykin-api-clients-tests  # once
docker compose -f docker/postgres/compose.yaml up --detach --wait
docker compose -f docker/postgres/compose.yaml exec db psql -U postgres -c 'CREATE DATABASE "openklant"'
docker compose -f docker/open-klant/compose.yaml up --detach --wait
```

## Changing this stack

Every file in this directory except this README is part of the stack's *init
fingerprint*: the resolved compose configuration and the contents of all mounted files.
So are `../_shared/` and `../postgres/`. After any change, the next
`mac-test-services up open-klant` (or test run against live services) notices that the
database snapshots are out of date. It then removes the stack and its databases, runs
the init container again and re-seeds the baseline, which takes a few minutes.

Changes that don't need a rebuild, like comments, still trigger it. This README
doesn't.

Bumping the image tag changes the API version in the recorded cassettes. Re-record the
affected tests (`--record-mode=rewrite`) in the same change.
