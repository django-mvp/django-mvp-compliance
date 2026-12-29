"""The demo, seeded once for the run, and what its tests sign in as."""

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command


@pytest.fixture(scope="session")
def django_db_setup(django_db_setup, django_db_blocker):
    """Seed the demo's test database with the command a contributor runs."""
    with django_db_blocker.unblock():
        call_command("seed_demo", verbosity=0)


def person(username):
    return get_user_model().objects.get(username=username)


@pytest.fixture
def signed_in(client):
    def sign_in(username):
        client.force_login(person(username))
        return client

    return sign_in
