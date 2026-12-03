"""
Create (or update) a test superuser and, optionally, its DRF API token.

For products that can't create their admin user from environment variables, or can't
configure API tokens through setup-configuration. Run inside a product container, after
the migrations, with ``python src/manage.py shell < bootstrap_user.py``. Only relies on
public Django/DRF models, never on product-internal models, so it survives product
upgrades.

Environment variables:

* ``BOOTSTRAP_USERNAME`` (required)
* ``BOOTSTRAP_PASSWORD`` (optional) - for logging in to the admin while debugging.
  Without it, the user can't log in, e.g. for an API-only user.
* ``BOOTSTRAP_TOKEN`` (optional) - the fixed ``rest_framework.authtoken`` token key.
"""

import os

from django.contrib.auth import get_user_model

User = get_user_model()

username = os.environ["BOOTSTRAP_USERNAME"]
user, _ = User.objects.update_or_create(
    **{User.USERNAME_FIELD: username},
    defaults={"is_staff": True, "is_superuser": True, "is_active": True},
)
if password := os.environ.get("BOOTSTRAP_PASSWORD"):
    user.set_password(password)
else:
    user.set_unusable_password()
user.save()

if token := os.environ.get("BOOTSTRAP_TOKEN"):
    from rest_framework.authtoken.models import Token

    # the key is the primary key, so replace rather than update
    Token.objects.filter(user=user).exclude(key=token).delete()
    Token.objects.get_or_create(user=user, key=token)

print(f"Bootstrapped user {username!r} (API token: {'yes' if token else 'no'}).")
