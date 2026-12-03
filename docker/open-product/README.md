# Open Product

[Open Product](https://github.com/maykinmedia/open-product) test stack, managed by
`mac-test-services`.

- **Image:** `maykinmedia/open-product:1.10.0`. The tag is the single source of truth
  for the API version in the recorded cassettes, so it isn't configurable through the
  environment.
- **URL:** http://localhost:8340. On the shared `maykin-api-clients-tests` network:
  `http://open-product:8000`.
- **API credentials:** `Authorization: Token 75167ed1457337f6c27022ae772ba79a351b053a`,
  of the `api-client` user. Open Product has no setup-configuration step for API
  credentials ([open-product#407](https://github.com/maykinmedia/open-product/issues/407)),
  so the init container bootstraps this user and its fixed DRF token
  (`BOOTSTRAP_TOKEN`).
- **Admin login:** `admin` / `admin`, created by the image's own start script
  (`OPENPRODUCT_SUPERUSER_USERNAME`, `OPENPRODUCT_SUPERUSER_PASSWORD` on the `web`
  service).
- **Database:** `openproduct` in the shared Postgres cluster (`DB_HOST=postgres`), as the
  `postgres` superuser. Redis is the stack's own `redis` service and isn't shared.

## Services

- `redis`: cache and celery broker.
- `init`: runs the migrations, creates the API user and token with
  `../_shared/bootstrap_user.py`, then exits. There's no setup-configuration: nothing in
  it is relevant for the client tests.

  It deliberately doesn't run `/load_upl.sh`, which downloads from the internet.
- `web`: the API. The image doesn't include the `maykin-common` health-check CLI (yet,
  [open-product#406](https://github.com/maykinmedia/open-product/issues/406)), so the
  healthcheck fetches `/admin/login/` with Python instead.

## Notable settings

- `DB_CONN_MAX_AGE=0` and `DB_POOL_ENABLED=false`: no persistent connections or pools.
  The service manager resets the stack by dropping and re-creating the database, which
  would break kept-open connections.
- `NOTIFICATIONS_DISABLED=true`: there's no Open Notificaties in the test setup.
- `DISABLE_2FA=true`, `OTEL_SDK_DISABLED=true`, and a single uWSGI process with 4
  threads to keep memory use low.

## Baseline data

`seed_open_product_themes` in `service-manager/src/mac_test_services/definitions.py`
creates a top-level theme.

## Starting it by hand

Normally `mac-test-services up open-product` does this, and it also prepares the database and
the baseline snapshot. The stack needs the shared Postgres cluster (see
`../postgres/README.md`), because compose can't wait for a service in another project:

```bash
docker network create maykin-api-clients-tests  # once
docker compose -f docker/postgres/compose.yaml up --detach --wait
docker compose -f docker/postgres/compose.yaml exec db psql -U postgres -c 'CREATE DATABASE "openproduct"'
docker compose -f docker/open-product/compose.yaml up --detach --wait
```

## Changing this stack

Every file in this directory except this README is part of the stack's *init
fingerprint*: the resolved compose configuration and the contents of all mounted files.
So are `../_shared/` and `../postgres/`. After any change, the next
`mac-test-services up open-product` (or test run against live services) notices that the
database snapshots are out of date. It then removes the stack and its databases, runs
the init container again and re-seeds the baseline, which takes a few minutes.

Changes that don't need a rebuild, like comments, still trigger it. This README
doesn't.

Bumping the image tag changes the API version in the recorded cassettes. Re-record the
affected tests (`--record-mode=rewrite`) in the same change.
