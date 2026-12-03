# Open Forms

[Open Forms](https://github.com/open-formulieren/open-forms) test stack, managed by
`mac-test-services`.

- **Image:** `openformulieren/open-forms:4.0.10`. The tag is the single source of truth
  for the API version in the recorded cassettes, so it isn't configurable through the
  environment.
- **URL:** http://localhost:8341. On the shared `maykin-api-clients-tests` network:
  `http://open-forms:8000`.
- **API credentials:** `Authorization: Token 1a0c4a8c3b0cd2d8bf0e2f5cb2e9f3ec08a3b6c1`.
  Open Forms has no setup-configuration step for its own API credentials, so the init
  container bootstraps a superuser with this fixed DRF token (`BOOTSTRAP_TOKEN`).
- **Admin login:** `admin` / `admin`.
- **Database:** `openforms` in the shared Postgres cluster (`DB_HOST=postgres`), as the
  `postgres` superuser. Redis is the stack's own `redis` service and isn't shared.

## Services

- `redis`: cache and celery broker.
- `init`: runs the migrations, creates the admin user and API token with
  `../_shared/bootstrap_user.py`, then exits. There's no setup-configuration: nothing in
  it is relevant for the client tests.
- `web`: the API, healthy once `maykin-common health-check` passes.

There is no celery worker: submission processing (registration, PDFs, emails) isn't
relevant for the client tests.

## Notable settings

- `test_settings.py` is mounted as `openforms.conf.maykin_api_clients_tests` and used
  as `DJANGO_SETTINGS_MODULE`. It's the docker settings with `CONN_MAX_AGE = 0`: Open
  Forms hardcodes `CONN_MAX_AGE = 60` with no environment variable to change it. The
  service manager resets the stack by dropping and re-creating the database, which
  would break kept-open connections.
- `DISABLE_2FA=true`, `OTEL_SDK_DISABLED=true`, and a single uWSGI process with 4
  threads to keep memory use low.

## Starting it by hand

Normally `mac-test-services up open-forms` does this, and it also prepares the database and
the baseline snapshot. The stack needs the shared Postgres cluster (see
`../postgres/README.md`), because compose can't wait for a service in another project:

```bash
docker network create maykin-api-clients-tests  # once
docker compose -f docker/postgres/compose.yaml up --detach --wait
docker compose -f docker/postgres/compose.yaml exec db psql -U postgres -c 'CREATE DATABASE "openforms"'
docker compose -f docker/open-forms/compose.yaml up --detach --wait
```

## Changing this stack

Every file in this directory except this README is part of the stack's *init
fingerprint*: the resolved compose configuration and the contents of all mounted files.
So are `../_shared/` and `../postgres/`. After any change, the next
`mac-test-services up open-forms` (or test run against live services) notices that the
database snapshots are out of date. It then removes the stack and its databases, runs
the init container again and re-seeds the baseline, which takes a few minutes.

Changes that don't need a rebuild, like comments, still trigger it. This README
doesn't.

Bumping the image tag changes the API version in the recorded cassettes. Re-record the
affected tests (`--record-mode=rewrite`) in the same change.
