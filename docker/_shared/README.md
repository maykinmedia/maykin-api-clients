# Shared files

Files that more than one product stack mounts.

## `bootstrap_user.py`

Creates (or updates) a test superuser and, optionally, its DRF API token. It's for
products that can't create their admin user from environment variables (Open Klant,
Open Forms) or can't configure API tokens through setup-configuration (Open Product,
Open Forms). The init containers run it after the migrations:

```bash
python src/manage.py shell < /bootstrap/bootstrap_user.py
```

It only uses public Django/DRF models, never product-internal models, so it survives
product upgrades.

Environment variables:

- `BOOTSTRAP_USERNAME` (required)
- `BOOTSTRAP_PASSWORD` (optional): for logging in to the admin while debugging.
  Without it the user can't log in, e.g. for an API-only user.
- `BOOTSTRAP_TOKEN` (optional): a fixed `rest_framework.authtoken` token key.

## Changing these files

The files in this directory, except this README, are part of the *init fingerprint*
of **every** product stack. After a change, the next `mac-test-services up` (or test
run against live services) rebuilds the database snapshots of every product: the init
container runs again and the baseline is re-seeded, which takes a few minutes per
product.
