# Shared Postgres

One Postgres/PostGIS cluster for all product stacks, managed by `mac-test-services`.
Every product gets its own databases in it. Redis is **not** shared: each product
stack has its own.

- Compose project: `mac-tests-postgres`
- Reachable from the product stacks as `postgres:5432`, through the shared
  `maykin-api-clients-tests` network.
- Published on the host as `127.0.0.1:54320`, only on the loopback interface because
  there is no password. The service manager connects there with psycopg. The port must
  match `POSTGRES_PORT` in `mac_test_services/definitions.py`.
- User `postgres`, no password (`trust` authentication).

## Databases

For each product, the service manager creates:

| Database          | Contents                                                       |
| ----------------- | -------------------------------------------------------------- |
| `<db>`            | What the product uses, e.g. `openzaak`                         |
| `<db>_init`       | Template: the state right after the init container ran         |
| `<db>_baseline`   | Template: `<db>_init` plus the seeded baseline data            |

The service manager creates the databases. `init.sql` can't do that, because it only
runs when the cluster is first created, while the manager drops and re-creates product
databases on `down`, on resets and when a stack is out of date. Instead, `init.sql`
installs the `postgis` and `pg_trgm` extensions in `template1`, so every database
created later has them. Open Zaak needs both.

Inspect the cluster with:

```bash
psql -h 127.0.0.1 -p 54320 -U postgres -l
```

## Settings

- `postgis/postgis:17-3.5`, pinned to `linux/amd64`: there is no arm64 image, so it
  runs emulated on Apple Silicon. All products support Postgres 17.
- `fsync=off`, `synchronous_commit=off`, `full_page_writes=off`: the data is
  disposable, so durability is traded for speed.
- The healthcheck connects over TCP (`-h 127.0.0.1`). On first start, the entrypoint
  runs `init.sql` on a temporary server that only listens on the Unix socket and then
  restarts it. A socket check would report healthy too early.

## Starting it by hand

`mac-test-services up <product>` starts this stack first, because the product stacks
can't `depends_on` a service in another compose project. To start it by hand:

```bash
docker network create maykin-api-clients-tests  # once
docker compose -f docker/postgres/compose.yaml up --detach --wait
```

`mac-test-services down` / `stop` without names remove or stop it, together with all
product stacks. Removing a single product only drops that product's databases.

## Changing this stack

The files in this directory, except this README, are part of the *init fingerprint*
of **every** product stack. After a change, the next `mac-test-services up` (or test
run against live services) rebuilds the database snapshots of every product: the init
container runs again and the baseline is re-seeded, which takes a few minutes per
product.

Changes to `compose.yaml` (e.g. a new image) only take effect once the cluster is
recreated with `mac-test-services down` (without names). That removes the databases and snapshots
of all products. A new Postgres major version can't reuse the old data anyway.
