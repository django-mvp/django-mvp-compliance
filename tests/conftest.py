"""Shared fixtures for the test suite."""

import importlib
from pathlib import Path
from urllib.parse import urlencode

import pytest
from django.contrib.auth.models import Permission
from django.core.cache import cache
from django.test import override_settings
from django.urls import clear_url_caches, reverse

from mvp_compliance.signals import version_published
from tests.factories import (
    AcceptanceFactory,
    DocumentFactory,
    NoteFactory,
    TopicFactory,
    UserFactory,
    VersionFactory,
)
from tests.kinds import Erases

#: The routes that follow the personal-data setting, the package's first.
URLCONF_MODULES = (
    "mvp_compliance.urls",
    "tests.urls",
    "tests.urls_package_only",
    "tests.urls_own_agree_page",
)


def reload_urlconf():
    """Import the routes again, so they follow the settings as they stand."""
    for name in URLCONF_MODULES:
        importlib.reload(importlib.import_module(name))
    clear_url_caches()


@pytest.fixture
def declare():
    """Declare kinds of personal data by dotted path, with the routes following.

    Called with no path it declares nothing held, which is a declaration.
    """
    overrides = []

    def declare_kinds(*paths):
        override = override_settings(MVP_COMPLIANCE_PERSONAL_DATA=list(paths))
        override.enable()
        overrides.append(override)
        reload_urlconf()

    yield declare_kinds
    for override in reversed(overrides):
        override.disable()
    reload_urlconf()


@pytest.fixture
def site_languages():
    """Offer English, German and French, so a test can translate into two of them.

    ``tests/settings.py`` sets no ``LANGUAGES``, so a test that does not ask for
    this fixture runs the case where the site offers none.
    """
    with override_settings(
        LANGUAGES=[("en", "English"), ("de", "German"), ("fr", "French")]
    ):
        yield


@pytest.fixture
def stored_files(settings, tmp_path):
    """An empty folder for the files the tests store, and where they are read from."""
    settings.MEDIA_ROOT = tmp_path
    return tmp_path


PROJECT_TEMPLATES = Path(__file__).parent / "project_templates"


@pytest.fixture
def signed_in(client, user):
    """The test client, signed in as ``user``."""
    client.force_login(user)
    return client


@pytest.fixture
def project_templates(settings):
    """Point the template loaders at a directory of project templates first."""
    templates = [dict(engine) for engine in settings.TEMPLATES]
    templates[0]["DIRS"] = [PROJECT_TEMPLATES]
    settings.TEMPLATES = templates


@pytest.fixture
def translation_publisher(db):
    """Somebody who may write translations and put them live, and nothing else."""
    return grant(
        UserFactory(is_staff=True),
        "add_translation",
        "change_translation",
        "view_translation",
        "view_version",
        "publish_translation",
    )


@pytest.fixture
def user(db):
    return UserFactory()


@pytest.fixture
def topic(db):
    return TopicFactory()


@pytest.fixture
def note(db):
    return NoteFactory()


@pytest.fixture
def acceptance(db):
    return AcceptanceFactory()


@pytest.fixture
def document(db):
    return DocumentFactory()


@pytest.fixture(autouse=True)
def forget_erasures():
    """Start each test with no erasure recorded by the test kind that records them."""
    Erases.erased.clear()


@pytest.fixture(autouse=True)
def empty_cache():
    """Start every test with an empty cache, so no comparison is carried over."""
    cache.clear()


@pytest.fixture
def draft(db):
    return VersionFactory()


@pytest.fixture
def pending_version(db):
    """A version locked for translation."""
    return VersionFactory(pending=True)


@pytest.fixture
def published_version(db):
    version = VersionFactory()
    version.publish()
    return version


#: Everything the authoring surface needs short of publishing.
DOCUMENT_WORK = (
    "view_document",
    "add_document",
    "change_document",
    "delete_document",
    "view_version",
    "add_version",
    "change_version",
    "delete_version",
)


def grant(user, *codenames):
    """Give a user the named permissions on this package's models."""
    user.user_permissions.add(
        *Permission.objects.filter(
            content_type__app_label="mvp_compliance", codename__in=codenames
        )
    )
    return user


@pytest.fixture
def editor(db):
    return grant(UserFactory(is_staff=True), *DOCUMENT_WORK)


@pytest.fixture
def publisher(db):
    return grant(UserFactory(is_staff=True), *DOCUMENT_WORK, "publish_version")


@pytest.fixture
def approver(db):
    return grant(UserFactory(is_staff=True), "view_version", "publish_version")


@pytest.fixture
def disclosure_producer(db):
    return grant(UserFactory(is_staff=True), "produce_disclosure")


@pytest.fixture
def everything_else(db):
    codenames = Permission.objects.filter(
        content_type__app_label="mvp_compliance"
    ).exclude(codename="produce_disclosure")
    return grant(
        UserFactory(is_staff=True), *codenames.values_list("codename", flat=True)
    )


@pytest.fixture
def staff_without_permissions(db):
    return UserFactory(is_staff=True)


@pytest.fixture
def visitor(db):
    return UserFactory()


@pytest.fixture
def connect():
    connected = []

    def connect_receiver(receiver):
        version_published.connect(receiver, weak=False)
        connected.append(receiver)
        return receiver

    yield connect_receiver
    for receiver in connected:
        version_published.disconnect(receiver)


@pytest.fixture
def announcements(connect):
    received: list[dict] = []

    def record(sender, **kwargs):
        received.append({"sender": sender, **kwargs})

    connect(record)
    return received


def agreement_address(destination=None):
    """The page that asks, carrying ``destination`` as the address to go on to."""
    address = reverse("mvp_compliance:agree")
    if destination is None:
        return address
    return f"{address}?{urlencode({'next': destination})}"
