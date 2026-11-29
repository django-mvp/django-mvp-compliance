"""The demo project's user app."""

from django.apps import AppConfig


class UsersConfig(AppConfig):
    """Holds the user model django-mvp stores each person's preferences on."""

    name = "demo.users"
    label = "users"
