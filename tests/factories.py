"""factory_boy factories for the models the test suite builds.

One factory per model. Downstream tests build their fixtures on these
instead of hand-constructing documents, versions and users.
"""

import factory
from django.contrib.auth import get_user_model
from django.utils import timezone

from mvp_compliance.models import Acceptance, Document, Translation, Version
from tests.models import Note, Topic


class UserFactory(factory.django.DjangoModelFactory):
    """Build a saved user of the project's own user model.

    Staff status and permissions are overridden at the call site rather than
    by subclassing this — ``UserFactory(is_staff=True)``, and permissions
    added afterwards. The admin tests need several permission sets and a
    factory per set would be a factory per test.
    """

    class Meta:
        model = get_user_model()
        skip_postgeneration_save = True

    username = factory.Sequence(lambda n: f"person{n}")
    email = factory.LazyAttribute(lambda user: f"{user.username}@example.com")
    is_staff = False
    is_superuser = False

    @factory.post_generation
    def password(self, create, extracted, **kwargs):
        """Set a usable password, so the test client can sign this user in."""
        if not create:
            return
        self.set_password(extracted or "password")
        self.save(update_fields=["password"])


class DocumentFactory(factory.django.DjangoModelFactory):
    """Build a saved :class:`Document` with an app-wide-unique name."""

    class Meta:
        model = Document

    name = factory.Sequence(lambda n: f"Document {n}")
    slug = factory.Sequence(lambda n: f"document-{n}")


class VersionFactory(factory.django.DjangoModelFactory):
    """Build a saved :class:`Version`, auto-creating its owning document.

    ``number`` is left unset — the model assigns it in ``publish()``.
    ``pending=True`` calls ``lock_for_translation()``, and ``published=True``
    calls ``publish()``.
    """

    class Meta:
        model = Version
        skip_postgeneration_save = True

    document = factory.SubFactory(DocumentFactory)
    markdown = factory.Sequence(lambda n: f"Wording {n}")

    @factory.post_generation
    def pending(self, create, extracted, **kwargs):
        """Lock the version for translation through the model's own method when asked to."""
        if create and extracted:
            self.lock_for_translation()

    @factory.post_generation
    def published(self, create, extracted, **kwargs):
        """Publish the version through the model's own method when asked to."""
        if create and extracted:
            self.publish()


class TranslationFactory(factory.django.DjangoModelFactory):
    """Build a saved draft :class:`Translation` into German.

    The version is a pending one, since a draft cannot be translated. The site
    must offer the language: ask for the ``site_languages`` fixture.
    ``live=True`` calls ``publish()``, and ``live__publisher`` names who did.
    """

    class Meta:
        model = Translation
        skip_postgeneration_save = True

    version = factory.SubFactory(VersionFactory, pending=True)
    language = "de"
    markdown = factory.Sequence(lambda n: f"Übersetzung {n}")

    @factory.post_generation
    def live(self, create, extracted, **kwargs):
        """Put the wording live through the model's own method when asked to.

        ``live__publisher=<user>`` names who puts it live.
        """
        if create and extracted:
            self.publish(**kwargs)


class AcceptanceFactory(factory.django.DjangoModelFactory):
    """Build a saved :class:`Acceptance`, with its user and a published version."""

    class Meta:
        model = Acceptance

    user = factory.SubFactory(UserFactory)
    subject = factory.LazyAttribute(lambda o: str(o.user.pk))
    version = factory.SubFactory(VersionFactory, published=True)
    accepted_at = factory.LazyFunction(timezone.now)


class TopicFactory(factory.django.DjangoModelFactory):
    """Build a saved :class:`Topic` with a unique name."""

    class Meta:
        model = Topic

    name = factory.Sequence(lambda n: f"Topic {n}")


class NoteFactory(factory.django.DjangoModelFactory):
    """Build a saved :class:`Note`, auto-creating its owner.

    The topic, summary and attachment are left empty.
    """

    class Meta:
        model = Note

    owner = factory.SubFactory(UserFactory)
    title = factory.Sequence(lambda n: f"Note {n}")


def published(document, markdown="Wording"):
    """Publish a new version of ``document`` from Markdown and return it."""
    return VersionFactory(document=document, markdown=markdown, published=True)
