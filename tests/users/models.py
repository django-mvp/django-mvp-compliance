"""The user model: Django's user plus the preferences django-mvp keeps on it."""

from django.contrib.auth.models import AbstractUser
from mvp.models import PreferencesMixin


class User(PreferencesMixin, AbstractUser):
    """A person's account, carrying the preferences django-mvp stores on it."""

    class Meta(AbstractUser.Meta):
        swappable = "AUTH_USER_MODEL"
