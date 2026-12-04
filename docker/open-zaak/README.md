# Open Zaak

[Open Zaak](https://github.com/open-zaak/open-zaak) (the ZGW APIs) test stack, managed
by `mac-test-services`.

- **Image:** `openzaak/open-zaak:1.31.2`, pinned to `linux/amd64` because there is no
  arm64 image. The tag is the single source of truth for the API version in the
  recorded cassettes, so it isn't configurable through the environment.
- **URL:** http://localhost:8339. On the shared `maykin-api-clients-tests` network:
  `http://open-zaak:8000`.
- **API credentials:** ZGW JWT with client ID `test-client-id` and secret
  `test-secret-for-the-maykin-api-clients-tests`. The application has all
  authorizations (`setup_configuration/data.yaml`).
- **Admin login:** `admin` / `admin`, created by the image's own start script
  (`OPENZAAK_SUPERUSER_*`, `DJANGO_SUPERUSER_PASSWORD` on the `web` service). The email
  must be set: the script's default, `admin\@admin.org`, keeps its backslash under
  `/bin/sh` and fails validation
  ([open-zaak#2674](https://github.com/open-zaak/open-zaak/issues/2674)).
- **Database:** `openzaak` in the shared Postgres cluster (`DB_HOST=postgres`), as the
  `postgres` superuser. Redis is the stack's own `redis` service and isn't shared.

## Services

- `redis`: cache and celery broker.
- `init`: runs the migrations and `setup_configuration` with
  `setup_configuration/data.yaml`, then exits.
- `web`: the API, healthy once `/_healthz/livez/` responds.

## Notable settings

- `ALLOWED_HOSTS` is `localhost,127.0.0.1,open-zaak` and not `*`. With `*`, Open Zaak
  treats external URLs (e.g. the Selectielijst API) as its own.
- `SITE_DOMAIN=localhost:8339`: the domain Open Zaak builds absolute URLs with.
- `DB_CONN_MAX_AGE=0` and `DB_POOL_ENABLED=false`: no persistent connections or pools.
  The service manager resets the stack by dropping and re-creating the database, which
  would break kept-open connections.
- `JWT_EXPIRY` and `JWT_LEEWAY` are huge, so the JWTs in recorded cassettes never
  expire when the tests are re-run against a live stack.
- `NOTIFICATIONS_DISABLED=true`: there's no Open Notificaties in the test setup.
- `DISABLE_2FA=true`, `OTEL_SDK_DISABLED=true`, and a single uWSGI process with 4
  threads to keep memory use low.

## Starting it by hand

Normally `mac-test-services up open-zaak` does this, and it also prepares the database and
the baseline snapshot. The stack needs the shared Postgres cluster (see
`../postgres/README.md`), because compose can't wait for a service in another project:

```bash
docker network create maykin-api-clients-tests  # once
docker compose -f docker/postgres/compose.yaml up --detach --wait
docker compose -f docker/postgres/compose.yaml exec db psql -U postgres -c 'CREATE DATABASE "openzaak"'
docker compose -f docker/open-zaak/compose.yaml up --detach --wait
```

## Changing this stack

Every file in this directory except this README is part of the stack's *init
fingerprint*: the resolved compose configuration and the contents of all mounted files.
So are `../_shared/` and `../postgres/`. After any change, the next
`mac-test-services up open-zaak` (or test run against live services) notices that the
database snapshots are out of date. It then removes the stack and its databases, runs
the init container again and re-seeds the baseline, which takes a few minutes.

Changes that don't need a rebuild, like comments, still trigger it. This README
doesn't.

Bumping the image tag changes the API version in the recorded cassettes. Re-record the
affected tests (`--record-mode=rewrite`) in the same change.
