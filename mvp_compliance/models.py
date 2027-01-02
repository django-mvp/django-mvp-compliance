"""Documents and their versions."""

import dataclasses
import operator
from collections.abc import Iterable, Sequence
from datetime import datetime
from functools import partial, reduce
from typing import TYPE_CHECKING, Any, cast

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator, validate_ipv46_address
from django.db import IntegrityError, OperationalError, models, transaction
from django.db.models.deletion import Collector
from django.utils import timezone
from django.utils.translation import (
    get_language_info,
    get_supported_language_variant,
)
from django.utils.translation import gettext_lazy as _

from mvp_compliance.conf import (
    acceptances_survive_account_removal,
    declared_documents,
    record_ip_address,
)
from mvp_compliance.exceptions import (
    DeclaredDocumentError,
    PublishedTranslationError,
    PublishedVersionError,
    PublishError,
    RecordedAcceptanceError,
    RecordError,
    TranslationError,
)
from mvp_compliance.rendering import render_markdown
from mvp_compliance.signals import (
    translation_published,
    translation_returned_to_draft,
    version_pending,
    version_published,
    version_returned_to_draft,
)

if TYPE_CHECKING:
    from django.contrib.auth.models import AbstractBaseUser
    from django.http import HttpRequest

#: Everything a published version carries except its standing. The one change a
#: published version ever undergoes is draft -> current -> superseded.
PUBLISHED_FROZEN_FIELDS = (
    "document",
    "number",
    "markdown",
    "summary",
    "html",
    "published_at",
    "publisher",
    "publisher_subject",
)

#: What a pending version, locked for translation, may no longer change. It is
#: a draft in every other respect, so nothing else is held.
PENDING_FROZEN_FIELDS = (
    "document",
    "markdown",
    "summary",
)


class SiteLanguages:
    """The site's languages: the one a version is written in and those it is offered in.

    Each is read from the settings when called, never when imported, so a change
    to ``LANGUAGE_CODE`` or ``LANGUAGES`` takes effect on the next call.
    """

    @staticmethod
    def main() -> str:
        """Return the code of the language a version's own wording is in.

        Returns:
            ``LANGUAGE_CODE`` resolved against the site's ``LANGUAGES``, so
            ``en-us`` stands for ``en``. ``LANGUAGE_CODE`` as written when none
            matches.
        """
        try:
            return get_supported_language_variant(settings.LANGUAGE_CODE)
        except LookupError:
            return settings.LANGUAGE_CODE

    @staticmethod
    def name(code: str) -> str:
        """Name a language for a person.

        Args:
            code: A language code.

        Returns:
            The label the site gave it in ``LANGUAGES``, else Django's name for
            it, else the code itself.
        """
        sites_own = dict(settings.LANGUAGES)
        if code in sites_own:
            return str(sites_own[code])
        try:
            return str(get_language_info(code)["name"])
        except KeyError:
            return code

    @classmethod
    def offered(cls) -> list[tuple[str, str]]:
        """Return the languages a version can be translated into.

        Django's default ``LANGUAGES`` lists every language it ships, so none is
        offered until the site sets its own.

        Returns:
            A ``(code, name)`` pair for each language in the site's
            ``LANGUAGES`` except the main language. Empty while ``LANGUAGES`` is
            not overridden.
        """
        # The type stubs leave out ``LazySettings.is_overridden``.
        if not cast(Any, settings).is_overridden("LANGUAGES"):
            return []
        main = cls.main()
        return [(code, str(name)) for code, name in settings.LANGUAGES if code != main]


def same_wording(one: str, other: str) -> bool:
    """Say whether two wordings say the same thing.

    Line endings and surrounding whitespace are ignored. A browser stores
    a text area's content with a carriage return before every newline, and
    a trailing newline depends on how the wording was entered.

    Args:
        one: A wording in Markdown.
        other: Another wording in Markdown.

    Returns:
        ``True`` when a reader would see no difference between them.
    """
    return one.replace("\r\n", "\n").strip() == other.replace("\r\n", "\n").strip()


def is_simultaneous_write(failure: Exception) -> bool:
    """Say whether a database error is two writers meeting, rather than a defect.

    SQLite takes no row locks, so two publications of one document that start
    together fail on the second write instead of waiting: with a locked database
    or with the unique number or the one version in force already taken.

    Args:
        failure: The error the write raised.

    Returns:
        Whether the database driver's own code says a lock could not be taken,
        a deadlock or serialisation failure was resolved against this writer,
        or a unique constraint was filled first by another. The code is read,
        never the message, which follows the server's language.
    """
    cause = failure.__cause__
    sqlite_code = getattr(cause, "sqlite_errorcode", None)
    if sqlite_code is not None:
        # SQLITE_BUSY, SQLITE_LOCKED, and a primary key or unique violation.
        return bool(sqlite_code in (5, 6, 1555, 2067))
    state = getattr(cause, "sqlstate", None) or getattr(cause, "pgcode", None)
    if state is not None:
        # Unique violation, serialisation failure, deadlock.
        return bool(state in ("23505", "40001", "40P01"))
    arguments = getattr(cause, "args", ())
    # MySQL and MariaDB: duplicate entry, lock wait timeout, deadlock.
    return bool(arguments and arguments[0] in (1062, 1205, 1213))


#: A slug is lowercase letters and digits, joined by single hyphens. Django's
#: own ``SlugField`` validator also accepts capitals and underscores, which no
#: address of the pages matches (FS-001 US-10).
lowercase_slug = RegexValidator(
    regex=r"^[a-z0-9]+(?:-[a-z0-9]+)*\Z",
    message=_("Use lowercase letters, digits and single hyphens only."),
    code="invalid",
)


def unreserved_slug(value: str) -> None:
    """Refuse a slug that an address of the package's pages already answers to.

    Args:
        value: The slug being validated.

    Raises:
        ValidationError: With code ``reserved`` when ``value`` is in
            ``Document.RESERVED_SLUGS``.
    """
    if value in Document.RESERVED_SLUGS:
        raise ValidationError(
            _("This slug is reserved for another page. Choose a different one."),
            code="reserved",
        )


class DocumentQuerySet(models.QuerySet):
    """Answers what a person has outstanding, and keeps a fixed slug fixed."""

    def update(self, **kwargs: Any) -> int:
        """Refuse a new slug for any declared document or any with a published version.

        ``bulk_update()`` calls this, so it is covered too.

        A new slug is held to the same rules as one typed into the admin: lowercase
        letters, digits and single hyphens, and not one the package's own pages
        answer to. One that breaks them raises ``ValidationError``.

        Args:
            **kwargs: The fields to write and their values.

        Returns:
            The number of rows updated.

        Raises:
            DeclaredDocumentError: When ``slug`` is in the update and a row's stored
                slug is declared.
            PublishedVersionError: When ``slug`` is in the update and a row has a
                published version.
        """
        if "slug" in kwargs:
            if isinstance(kwargs["slug"], str):
                lowercase_slug(kwargs["slug"])
                unreserved_slug(kwargs["slug"])
            if self.filter(slug__in=declared_documents()).exists():
                raise DeclaredDocumentError(Document.DECLARED_SLUG_MESSAGE)
            if self.filter(
                versions__status__in=[Version.Status.CURRENT, Version.Status.SUPERSEDED]
            ).exists():
                raise PublishedVersionError(Document.SLUG_FIXED_MESSAGE)
        return super().update(**kwargs)

    def bulk_update(
        self, objs: Iterable[Any], fields: Iterable[str], *args: Any, **kwargs: Any
    ) -> int:
        """Hold a new slug to the slug rules before it is written.

        A document whose slug breaks them raises ``ValidationError``.

        Args:
            objs: The documents to write.
            fields: The names of the fields to write.
            *args: Passed on to ``bulk_update()``.
            **kwargs: Passed on to ``bulk_update()``.

        Returns:
            The number of rows updated.
        """
        objs = list(objs)
        if "slug" in fields:
            for obj in objs:
                lowercase_slug(obj.slug)
                unreserved_slug(obj.slug)
        return super().bulk_update(objs, fields, *args, **kwargs)

    def readable(self) -> "DocumentQuerySet":
        """Narrow to the documents with a version in force, loading nothing more.

        A document with only drafts, or none at all, is absent: nothing of it
        is published for a visitor to read (FS-004 US-1). Use :meth:`in_force`
        when the version itself is read.

        Returns:
            The documents a visitor can read.
        """
        return self.filter(versions__status=Version.Status.CURRENT)

    def in_force(self) -> "DocumentQuerySet":
        """Every document with a version in force, each carrying it on ``current_versions``.

        The documents :meth:`readable` names. The version is prefetched so a
        page reading it costs no further query per document.
        """
        return self.readable().prefetch_related(
            models.Prefetch(
                "versions",
                queryset=Version.objects.current(),
                to_attr="current_versions",
            )
        )

    def outstanding_for(self, user: "AbstractBaseUser") -> "DocumentQuerySet":
        """Narrow to the documents whose version in force ``user`` has not accepted.

        One query with a subquery rather than a loop, so the cost does not
        grow with the number of documents (FS-007 US-5). A document with no version
        in force is not outstanding: there is nothing in force to accept. Nor is
        a notice: nobody accepts one, so nothing of it is ever outstanding.

        Args:
            user: The account to ask about.

        Returns:
            The documents with a version in force that ``user`` has not
            accepted, notices left out. Nothing for a visitor who is not
            signed in, who has no primary key and nothing to accept
            (FS-003 US-3).
        """
        if user.pk is None:
            return self.none()
        subject = Acceptance.subject_of(user)
        accepted = Acceptance.objects.filter(
            subject=subject, version__status=Version.Status.CURRENT
        )
        return (
            self.filter(versions__status=Version.Status.CURRENT)
            .exclude(kind=Document.Kind.NOTICE)
            .exclude(pk__in=accepted.values("version__document_id"))
        )

    def enforced_outstanding_for(self, user: "AbstractBaseUser") -> "DocumentQuerySet":
        """Narrow to the outstanding documents that stop ``user`` until accepted.

        These are the documents ``outstanding_for`` names whose ``enforced`` is
        on: the ones a site that has switched the check on holds a person at
        the page that asks, where the rest are only offered.

        Args:
            user: The account to ask about.

        Returns:
            The outstanding documents for ``user`` that are enforced.
        """
        return self.outstanding_for(user).filter(enforced=True)


class DocumentManager(models.Manager["Document"]):
    """Forwards ``DocumentQuerySet``'s methods, the same shape as ``VersionManager``.

    A historical model in a migration gets the same slug rules
    (docs/adr/0004-migrations-are-the-one-route-immutability-cannot-close.md).
    """

    use_in_migrations = True

    def get_queryset(self) -> DocumentQuerySet:
        """Return a ``DocumentQuerySet``."""
        return DocumentQuerySet(self.model, using=self._db)

    def readable(self) -> DocumentQuerySet:
        """Return the documents with a version in force.

        Returns:
            The result of ``DocumentQuerySet.readable``.
        """
        return self.get_queryset().readable()

    def in_force(self) -> DocumentQuerySet:
        """Return the documents with a version in force, each carrying it.

        Returns:
            The result of ``DocumentQuerySet.in_force``.
        """
        return self.get_queryset().in_force()

    def outstanding_for(self, user: "AbstractBaseUser") -> DocumentQuerySet:
        """Return the documents whose version in force ``user`` has not accepted.

        Args:
            user: The account to ask about.

        Returns:
            The result of ``DocumentQuerySet.outstanding_for``.
        """
        return self.get_queryset().outstanding_for(user)

    def enforced_outstanding_for(self, user: "AbstractBaseUser") -> DocumentQuerySet:
        """Return the outstanding documents that stop ``user`` until accepted.

        Args:
            user: The account to ask about.

        Returns:
            The result of ``DocumentQuerySet.enforced_outstanding_for``.
        """
        return self.get_queryset().enforced_outstanding_for(user)


class Document(models.Model):
    """A named legal text with a lasting identity, such as a privacy policy.

    A document holds no wording of its own — every word lives in one of its
    versions. Its kind says whether people agree to it or only read it.
    """

    class Kind(models.TextChoices):
        AGREED = "agreed", _("Agreed to")
        NOTICE = "notice", _("Notice")

    name = models.CharField(
        _("name"),
        max_length=100,
        unique=True,
        help_text=_("The name this document is known by, such as “Privacy policy”."),
    )
    slug = models.SlugField(
        _("slug"),
        max_length=100,
        unique=True,
        validators=[lowercase_slug, unreserved_slug],
        help_text=_(
            "The document's identifier in its address, such as “privacy-policy”."
        ),
    )
    kind = models.CharField(
        _("kind"),
        max_length=10,
        choices=Kind.choices,
        default=Kind.AGREED,
        help_text=_(
            "Whether people agree to this document, such as a privacy policy, or only "
            "read it, such as an impressum. Nobody is ever asked to accept a notice."
        ),
    )
    enforced = models.BooleanField(
        _("enforced"),
        default=True,
        help_text=_(
            "Whether a person who has not accepted this document is stopped until "
            "they do, on a site that has switched the check on. Turn it off for a "
            "document that is published and offered but never required, such as a "
            "cookie policy. It never applies to a notice."
        ),
    )

    #: Slugs that name a page of the package, not a document. ``agreed`` is the
    #: list of what a person agreed to, ``agree`` the page that asks, ``data``
    #: the page a person downloads their data from, and ``delete`` and ``deleted``
    #: the pages for deleting an account; all sit ahead of the slug route.
    RESERVED_SLUGS = frozenset({"agreed", "agree", "data", "delete", "deleted"})

    SLUG_FIXED_MESSAGE = _(
        "A document's slug cannot be changed once a version of it has been published."
    )

    DECLARED_SLUG_MESSAGE = _(
        "The slug of a document the project declares cannot be changed."
    )

    objects = DocumentManager()

    class Meta:
        verbose_name = _("document")
        verbose_name_plural = _("documents")
        permissions = [
            (
                "skip_agreement",
                _("Can continue without accepting enforced documents"),
            )
        ]

    def __str__(self) -> str:
        """Return the document's name."""
        return self.name

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Refuse a new slug for a declared document or once a version is published.

        The name, kind and enforcement stay editable. A save whose ``update_fields``
        leaves the slug out never writes it, so it is not checked.

        Args:
            *args: Passed on to ``Model.save()``.
            **kwargs: Passed on to ``Model.save()``.

        Raises:
            DeclaredDocumentError: When the stored slug is declared.
            PublishedVersionError: When a version has been published.
        """
        update_fields = kwargs.get("update_fields")
        writes_slug = update_fields is None or "slug" in update_fields
        if self.pk is not None and writes_slug:
            stored = (
                type(self)
                .objects.filter(pk=self.pk)
                .values_list("slug", flat=True)
                .first()
            )
            if stored is not None and stored != self.slug:
                if stored in declared_documents():
                    raise DeclaredDocumentError(self.DECLARED_SLUG_MESSAGE)
                if self.versions.published().exists():
                    raise PublishedVersionError(self.SLUG_FIXED_MESSAGE)
        super().save(*args, **kwargs)

    @property
    def current(self) -> "Version | None":
        """The version in force, or ``None`` when nothing has been published."""
        return self.versions.current().first()

    def is_outstanding_for(self, user: "AbstractBaseUser") -> bool:
        """Say whether ``user`` has not accepted the version currently in force.

        Asks ``outstanding_for`` about this one document rather than
        expressing the rule a second time.

        Args:
            user: The account to ask about.

        Returns:
            ``True`` when a version is in force and ``user`` has not accepted
            it. ``False`` when nothing is in force, always for a notice, and
            for a visitor who is not signed in.
        """
        return Document.objects.outstanding_for(user).filter(pk=self.pk).exists()


class HeldRowsQuerySet(models.QuerySet):
    """Refuses every route that would change or delete a row that is held (Article XI).

    One rule for versions and translations: a subclass says which rows are held,
    by which fields, and what refusing says, and ``update()``, ``delete()`` and
    an upsert through ``bulk_create()`` all ask it. ``bulk_update()`` calls
    ``update()``, so it is covered too. A subclass names its concrete model
    rather than ``self.model``, so a historical model in a migration is refused
    the same way
    (docs/adr/0004-migrations-are-the-one-route-immutability-cannot-close.md).
    """

    #: What every refusal raises.
    refusal: type[Exception] = PublishedVersionError
    #: What refusing a delete says.
    delete_message: Any = ""

    def guards(self) -> "list[tuple[models.QuerySet, set[str], Any]]":
        """Say which rows are held against which keys.

        Returns:
            For each standing that holds fields: the rows of this queryset in
            it, the names and attnames of the fields it holds, and what
            refusing a change to them says.

        Raises:
            NotImplementedError: A subclass has not said.
        """
        raise NotImplementedError

    def held(self) -> "models.QuerySet":
        """Narrow to the rows that can never be deleted.

        Returns:
            The rows of this queryset that are held against a delete.

        Raises:
            NotImplementedError: A subclass has not said.
        """
        raise NotImplementedError

    def refuse_changes(self, keys: set[str]) -> None:
        """Refuse a write to ``keys`` that would reach a held row.

        The exception is the queryset's ``refusal``: ``PublishedVersionError``
        for versions, ``PublishedTranslationError`` for wordings.

        Args:
            keys: The names of the fields the write sets.

        Raises:
            self.refusal: When a held row is reached.
        """
        for rows, held_keys, message in self.guards():
            if held_keys & keys and rows.exists():
                raise self.refusal(message)

    def update(self, **kwargs: Any) -> int:
        """Refuse an update touching a held field of a held row.

        A row the update would reach that is held against it raises
        ``refusal``.

        Args:
            **kwargs: The fields to write and their values.

        Returns:
            The number of rows updated.
        """
        self.refuse_changes(set(kwargs))
        return super().update(**kwargs)

    def delete(self):
        """Refuse deleting while any row is held."""
        if self.held().exists():
            raise self.refusal(self.delete_message)
        return super().delete()

    def bulk_create(self, objs: Iterable[Any], *args: Any, **kwargs: Any) -> list:
        """Refuse an upsert that would rewrite a held field of a held row.

        ``bulk_create(update_conflicts=True)`` writes through to existing rows
        without calling ``update()``. Which rows it reaches depends on what
        the new rows share with stored ones in ``unique_fields``, not on their
        primary keys, so the upsert is refused whenever any row is held and a
        held field is among ``update_fields``. Nothing legitimate upserts a
        held field. Such an upsert raises ``refusal``.

        Args:
            objs: The rows to write.
            *args: Passed on to ``bulk_create()``.
            **kwargs: Passed on to ``bulk_create()``.

        Returns:
            The rows written.
        """
        objs = list(objs)
        if kwargs.get("update_conflicts"):
            self.refuse_changes(set(kwargs.get("update_fields") or ()))
        return super().bulk_create(objs, *args, **kwargs)


class FrozenRow(models.Model):
    """What a version and a translation share: fields that freeze, and who published.

    Attributes:
        frozen_field_names: The names of the fields that stop changing, which a
            subclass sets.
        changed_since_read_message: What publishing a row says when its wording
            changed since it was read.
        status: The row's standing. ``current`` and ``superseded`` mean it has
            been published or put live.
        publisher_id: The primary key of the account that published the row.
        publisher_subject: The publisher's identifier as text, kept when the
            account is deleted.
    """

    frozen_field_names: tuple[str, ...] = ()
    changed_since_read_message: Any = ""

    status: Any
    publisher_id: Any
    publisher_subject: str

    class Meta:
        abstract = True

    @classmethod
    def frozen_fields(cls) -> list[models.Field]:
        """Return the fields that may never change once the row is held.

        Returns:
            The fields named in ``frozen_field_names``.
        """
        return [
            cast(models.Field, cls._meta.get_field(name))
            for name in cls.frozen_field_names
        ]

    @classmethod
    def frozen_field_keys(cls) -> set[str]:
        """Return each frozen field's name and attname.

        Returns:
            The names and attnames, so ``document_id`` is caught as well as
            ``document``.
        """
        keys: set[str] = set()
        for field in cls.frozen_fields():
            keys.add(field.name)
            keys.add(field.attname)
        return keys

    def stored_row(self) -> dict | None:
        """Return this row as the database holds it.

        Asks the database rather than Django's ``_state.adding``. An instance
        built with ``Model(pk=...)`` has never been fetched, so Django
        reports it as being added even though its write updates a stored row.

        Returns:
            The stored status and frozen fields, or ``None`` when no row exists.
        """
        if self.pk is None:
            return None
        attnames = [field.attname for field in self.frozen_fields()]
        stored = (
            type(self)
            ._default_manager.filter(pk=self.pk)
            .values("status", *attnames)
            .first()
        )
        return cast(dict | None, stored)

    def refuse_if_changed_since_read(self, stored: dict) -> None:
        """Refuse to act on wording this instance does not share with the stored row.

        Args:
            stored: The row as ``stored_row()`` returned it.

        Raises:
            PublishError: The stored ``markdown`` or ``summary`` differs from this
                instance's.
        """
        wording = (self.markdown, self.summary)  # type: ignore[attr-defined]
        if (stored["markdown"], stored["summary"]) != wording:
            raise PublishError(self.changed_since_read_message)

    @property
    def publisher_display(self) -> "str | None":
        """Say who published this row.

        Never the subject of an account that has been removed: it names
        nobody a reader could look up, so the row says the account is gone.

        Returns:
            The publisher's name, a note that the account was removed, or a
            note that nobody was recorded. ``None`` for a row never published.
        """
        if self.status not in ("current", "superseded"):
            return None
        if self.publisher_id is not None:
            return str(self.publisher)  # type: ignore[attr-defined]
        if self.publisher_subject:
            return str(_("Account removed"))
        return str(_("Unknown publisher"))


class VersionQuerySet(HeldRowsQuerySet):
    """Enforces that a published version's wording can never change (Article XI).

    A published row is held by every field of ``PUBLISHED_FROZEN_FIELDS`` and a
    pending one by ``PENDING_FROZEN_FIELDS``. ``status`` is written through
    here by nothing: a version's standing moves only when it is locked,
    returned to a draft or published, and which version was in force on a given
    day is part of the evidence.
    """

    refusal = PublishedVersionError
    delete_message: Any = _("A published version cannot be deleted.")
    status_message = _(
        "A version's standing changes only when it is locked for translation, "
        "returned to a draft or published."
    )

    def guards(self) -> "list[tuple[models.QuerySet, set[str], Any]]":
        """Hold a published row by its frozen fields, a pending one by its wording."""
        return [
            (
                self.published(),
                Version.frozen_field_keys(),
                _("A published version's wording and publisher cannot be changed."),
            ),
            (
                self.pending(),
                Version.pending_frozen_field_keys(),
                _("A version locked for translation cannot have its wording changed."),
            ),
        ]

    def held(self) -> "models.QuerySet":
        """Hold every published row against a delete."""
        return self.published()

    def update(self, **kwargs: Any) -> int:
        """Refuse a write to a held field, and any write to ``status``.

        Publishing supersedes the version in force through the plain base
        manager, the one route that may, once its replacement is being written.

        Args:
            **kwargs: The fields to write and their values.

        Returns:
            The number of rows updated.

        Raises:
            PublishedVersionError: A held field or ``status`` is written.
        """
        if "status" in kwargs:
            raise PublishedVersionError(self.status_message)
        return super().update(**kwargs)

    def bulk_create(self, objs: Iterable[Any], *args: Any, **kwargs: Any) -> list:
        """Refuse an upsert of a held field, and of ``status`` at all.

        Args:
            objs: The versions to write.
            *args: Passed on to ``bulk_create()``.
            **kwargs: Passed on to ``bulk_create()``.

        Returns:
            The versions written.

        Raises:
            PublishedVersionError: The upsert sets ``status``, or changes a held
                field of a held row.
        """
        if kwargs.get("update_conflicts") and "status" in (
            kwargs.get("update_fields") or ()
        ):
            raise PublishedVersionError(self.status_message)
        return super().bulk_create(objs, *args, **kwargs)

    def published(self) -> "VersionQuerySet":
        """Narrow to every version ever published, current or superseded.

        Returns:
            The published versions. Never a draft or a pending version.
        """
        return self.filter(
            status__in=[Version.Status.CURRENT, Version.Status.SUPERSEDED]
        )

    def drafts(self) -> "VersionQuerySet":
        """Narrow to the versions never published and not locked for translation.

        Returns:
            The drafts.
        """
        return self.filter(status=Version.Status.DRAFT)

    def pending(self) -> "VersionQuerySet":
        """Narrow to the drafts locked for translation.

        Returns:
            The pending versions.
        """
        return self.filter(status=Version.Status.PENDING)

    def current(self) -> "VersionQuerySet":
        """Narrow to the version in force.

        Returns:
            Zero or one row per document.
        """
        return self.filter(status=Version.Status.CURRENT)

    def missing_translation(self, language: str | None = None) -> "VersionQuerySet":
        """Narrow to the versions with no current translation.

        Drafts are never listed: they cannot be translated. A current wording of
        a pending version counts, whether or not the version is published yet.
        One query however many versions are read.

        Args:
            language: The language to ask about. ``None`` asks about every
                offered language, and lists a version missing any of them.

        Returns:
            The pending and published versions with no current translation in
            ``language``, or in some offered language. Empty when ``None`` is
            given and the site offers none.
        """
        languages = [language] if language else [c for c, _n in SiteLanguages.offered()]
        lacks = [
            ~models.Exists(
                Translation.objects.filter(
                    version=models.OuterRef("pk"),
                    language=code,
                    status=Translation.Status.CURRENT,
                )
            )
            for code in languages
        ]
        if not lacks:
            return self.none()
        return self.translatable().filter(reduce(operator.or_, lacks))

    def translatable(self) -> "VersionQuerySet":
        """Narrow to the versions a translation can be written for.

        Returns:
            The pending and published versions. A draft cannot be translated.
        """
        return self.exclude(status=Version.Status.DRAFT)

    def with_replaced_at(self) -> "VersionQuerySet":
        """Annotate ``replaced_at``: when the next published version took over.

        It is the ``published_at`` of the earliest version of the same document
        published after this one, and ``None`` for the version in force. Drafts
        never count. One query however many versions are read.
        """
        later = (
            Version.objects.published()
            .filter(
                document=models.OuterRef("document"),
                published_at__gt=models.OuterRef("published_at"),
            )
            .order_by("published_at")
        )
        return self.annotate(
            replaced_at=models.Subquery(later.values("published_at")[:1])
        )

    def since_last_accepted_by(self, user: "AbstractBaseUser") -> "VersionQuerySet":
        """Narrow to the versions published after the last one ``user`` accepted.

        Counted per document, from the latest of its versions ``user`` accepted.
        A document ``user`` has never accepted has no such versions. One query
        however many documents are read.

        Args:
            user: The account to ask about.

        Returns:
            The versions of each document ``user`` accepted that were published
            after the latest one they accepted.
        """
        last_accepted = (
            Acceptance.objects.for_person(user)
            .filter(version__document=models.OuterRef("document"))
            .order_by("-version__published_at")
        )
        # Never accepted leaves the annotation null, and nothing is later than null.
        return self.annotate(
            last_accepted_at=models.Subquery(
                last_accepted.values("version__published_at")[:1]
            )
        ).filter(published_at__gt=models.F("last_accepted_at"))


class VersionManager(models.Manager):
    """Gives a historical model in a migration the same guards.

    See docs/adr/0004-migrations-are-the-one-route-immutability-cannot-close.md.
    ``VersionQuerySet``'s methods are forwarded explicitly rather than through
    ``Manager.from_queryset()``
    (docs/adr/0006-version-manager-forwards-queryset-methods-explicitly.md).
    """

    use_in_migrations = True

    def get_queryset(self) -> VersionQuerySet:
        """Return a ``VersionQuerySet``."""
        return VersionQuerySet(self.model, using=self._db)

    def published(self) -> VersionQuerySet:
        """Return every version ever published.

        Returns:
            The result of ``VersionQuerySet.published``.
        """
        return self.get_queryset().published()

    def drafts(self) -> VersionQuerySet:
        """Return the versions never published and not locked for translation.

        Returns:
            The result of ``VersionQuerySet.drafts``.
        """
        return self.get_queryset().drafts()

    def pending(self) -> VersionQuerySet:
        """Return the versions locked for translation.

        Returns:
            The result of ``VersionQuerySet.pending``.
        """
        return self.get_queryset().pending()

    def current(self) -> VersionQuerySet:
        """Return the version in force.

        Returns:
            The result of ``VersionQuerySet.current``.
        """
        return self.get_queryset().current()

    def translatable(self) -> VersionQuerySet:
        """Return the versions a translation can be written for.

        Returns:
            The result of ``VersionQuerySet.translatable``.
        """
        return self.get_queryset().translatable()

    def with_replaced_at(self) -> VersionQuerySet:
        """Return every version annotated with when the next one took over.

        Returns:
            The result of ``VersionQuerySet.with_replaced_at``.
        """
        return self.get_queryset().with_replaced_at()

    def since_last_accepted_by(self, user: "AbstractBaseUser") -> VersionQuerySet:
        """Return the versions published after the last one ``user`` accepted.

        Args:
            user: The account to ask about.

        Returns:
            The result of ``VersionQuerySet.since_last_accepted_by``.
        """
        return self.get_queryset().since_last_accepted_by(user)

    def missing_translation(self, language: str | None = None) -> VersionQuerySet:
        """Return the versions with no current translation.

        Args:
            language: The language to ask about, or ``None`` for every offered one.

        Returns:
            The result of ``VersionQuerySet.missing_translation``.
        """
        return self.get_queryset().missing_translation(language)


class Version(FrozenRow):
    """One revision of a document, holding the Markdown its author wrote.

    Numbered and ordered by the package — never given a label or number by
    whoever writes it. A draft has no number: it gets one when it is
    published, so a document's published history has no gaps.
    """

    document = models.ForeignKey(
        Document,
        verbose_name=_("document"),
        help_text=_("The document this version belongs to."),
        related_name="versions",
        on_delete=models.PROTECT,
    )
    # Null rather than blank for a draft, so the unique constraint below holds
    # for published numbers alone on every backend.
    number = models.CharField(
        _("number"),
        max_length=20,
        null=True,
        blank=True,
        editable=False,
        help_text=_(
            "The year this version was published and its place among the "
            "document's versions published that year, such as 2026.2. "
            "Assigned at publication. Empty for a draft."
        ),
    )
    markdown = models.TextField(
        _("markdown"),
        help_text=_("The wording of this version, written in Markdown."),
    )
    summary = models.TextField(
        _("summary"),
        blank=True,
        help_text=_(
            "What changed since the version before, for a person who agreed to an "
            "earlier version and is asked to agree again. Plain text. Optional."
        ),
    )
    html = models.TextField(
        _("html"),
        blank=True,
        help_text=_(
            "The HTML a reader is served, rendered from the markdown once, "
            "at publication. Empty for a draft that has never been published."
        ),
    )

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        PENDING = "pending", _("Pending")
        CURRENT = "current", _("Current")
        SUPERSEDED = "superseded", _("Superseded")

    #: The standings a version holds before it is published.
    UNPUBLISHED = (Status.DRAFT, Status.PENDING)

    frozen_field_names = PUBLISHED_FROZEN_FIELDS
    changed_since_read_message: Any = _("This version has changed since it was read.")

    #: The moves of standing a save may make, which are the three the model's own
    #: methods make: locking a draft, returning a pending version to a draft,
    #: and publishing either.
    STATUS_MOVES = frozenset(
        {
            (Status.DRAFT, Status.PENDING),
            (Status.PENDING, Status.DRAFT),
            (Status.DRAFT, Status.CURRENT),
            (Status.PENDING, Status.CURRENT),
        }
    )

    status = models.CharField(
        _("status"),
        max_length=10,
        choices=Status.choices,
        default=Status.DRAFT,
        editable=False,
        help_text=_(
            "Whether this version is a draft, a draft locked for translation, "
            "the version currently in force, or superseded by a later one."
        ),
    )
    published_at = models.DateTimeField(
        _("published at"),
        null=True,
        blank=True,
        editable=False,
        help_text=_(
            "The moment this version was published. Null for a draft that has "
            "never been published."
        ),
    )
    # Cleared by account removal through the plain base manager (FS-001 US-7). Never set
    # Meta.base_manager_name: it would route that through VersionQuerySet.update()
    # and make removing an account raise.
    publisher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("publisher"),
        help_text=_(
            "The account that published this version. Empty for a draft, for a "
            "version published from code with nobody named, and once that "
            "account is removed."
        ),
        null=True,
        blank=True,
        editable=False,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    publisher_subject = models.CharField(
        _("publisher subject"),
        max_length=255,
        blank=True,
        default="",
        editable=False,
        db_index=True,
        help_text=_(
            "The publisher's primary key as text, written once at publication. "
            "It lets the version say an account was since removed after the "
            "link to it is cleared. Empty when nobody was recorded."
        ),
    )

    objects = VersionManager()

    class Meta:
        verbose_name = _("version")
        verbose_name_plural = _("versions")
        ordering = [
            "document",
            models.F("published_at").asc(nulls_last=True),
            "pk",
        ]
        # Writing a version and making one legally binding are different levels
        # of trust, so publishing has a permission of its own (FS-002 US-15).
        permissions = [("publish_version", _("Can publish a version"))]
        constraints = [
            models.UniqueConstraint(
                fields=["document", "number"],
                name="unique_version_number_per_document",
            ),
            models.UniqueConstraint(
                fields=["document"],
                # Matches Status.CURRENT's value directly — see the note on the
                # check constraint below about a nested Meta's name resolution.
                condition=models.Q(status="current"),
                name="one_current_version_per_document",
            ),
            models.CheckConstraint(
                # Status values are literal: a nested Meta cannot see Version.Status.
                # The published branch names both standings because status is the
                # one field the queryset guard lets through on a published row.
                condition=models.Q(
                    status__in=["draft", "pending"],
                    number__isnull=True,
                    published_at__isnull=True,
                    html="",
                    publisher__isnull=True,
                    publisher_subject="",
                )
                | (
                    models.Q(status__in=["current", "superseded"])
                    & models.Q(number__isnull=False)
                    & models.Q(published_at__isnull=False)
                    & ~models.Q(html="")
                ),
                name="version_status_agrees_with_its_publication",
            ),
        ]

    def __str__(self) -> str:
        """Return the document's name with the number, or its unpublished state."""
        if self.status == self.Status.PENDING:
            return f"{self.document} ({_('locked for translation')})"
        if self.number is None:
            return f"{self.document} ({_('draft')})"
        return f"{self.document} #{self.number}"

    @property
    def is_published(self) -> bool:
        """Whether this version has been published — current or superseded.

        A pending version is not: it is a draft locked for translation.
        """
        return self.status in (self.Status.CURRENT, self.Status.SUPERSEDED)

    @property
    def is_draft(self) -> bool:
        """Whether this version is a draft, its wording still free to change."""
        return bool(self.status == self.Status.DRAFT)

    @property
    def is_current(self) -> bool:
        """Whether this version is the one in force."""
        return bool(self.status == self.Status.CURRENT)

    @classmethod
    def pending_frozen_attnames(cls) -> list[str]:
        """Return the column name of each field a pending version may not change.

        Returns:
            The attnames of ``PENDING_FROZEN_FIELDS``, so ``document_id`` stands
            for ``document``.
        """
        return [
            cast(models.Field, cls._meta.get_field(name)).attname
            for name in PENDING_FROZEN_FIELDS
        ]

    @classmethod
    def pending_frozen_field_keys(cls) -> set[str]:
        """Return each pending-frozen field's name and attname.

        Returns:
            The names and attnames, so ``document_id`` is caught as well as
            ``document``.
        """
        return set(PENDING_FROZEN_FIELDS) | set(cls.pending_frozen_attnames())

    def lock_for_translation(self, by: "AbstractBaseUser | None" = None) -> None:
        """Lock this draft for translation, making it pending.

        Its document, wording and summary stop changing so translators work
        against text that will not move. It stays a draft in every other
        respect: no number, no standing, invisible to readers, and it can be
        discarded. Nothing is rendered or stored.

        Args:
            by: The account locking it. Kept for the signal that announces the
                lock; the lock itself records nobody.

        Raises:
            PublishError: The version is not a draft, its rendered output would
                be empty, or it says exactly what the version in force says.
                Nothing is written.
        """
        if self.status != self.Status.DRAFT:
            raise PublishError(_("Only a draft can be locked for translation."))
        if not render_markdown(self.markdown).strip():
            raise PublishError(_("Locking this would leave it with no output."))

        with transaction.atomic():
            document = Document.objects.select_for_update().get(pk=self.document_id)
            stored = self.stored_row()
            if stored is None or stored["status"] != self.Status.DRAFT:
                raise PublishError(_("This version is no longer a draft."))
            self.refuse_if_changed_since_read(stored)
            current = document.versions.current().first()
            if current is not None and same_wording(self.markdown, current.markdown):
                raise PublishError(
                    _("This says exactly what the version in force already says.")
                )
            self.status = self.Status.PENDING
            self.save(update_fields=["status"])
            # Last, as in publish(), so a rollback discards it.
            transaction.on_commit(
                partial(
                    version_pending.send_robust, sender=Version, version=self, by=by
                )
            )

    def return_to_draft(self, by: "AbstractBaseUser | None" = None) -> None:
        """Return this pending version to a draft, so its wording can change again.

        Every translation of it that was put live goes back to a draft with its
        wording kept, in the same transaction.

        Args:
            by: The account returning it. Kept for the signal that announces
                the return; the return itself records nobody.

        Raises:
            PublishError: The version is not pending. Nothing is written.
        """
        if self.status != self.Status.PENDING:
            raise PublishError(_("Only a version locked for translation can return."))

        with transaction.atomic():
            Document.objects.select_for_update().get(pk=self.document_id)
            # Translation.publish() locks this row, so one of the two finishes
            # first and the other reads the outcome.
            Version.objects.select_for_update().get(pk=self.pk)
            stored = self.stored_row()
            if stored is None or stored["status"] != self.Status.PENDING:
                raise PublishError(_("This version is no longer locked."))
            # Read again against the corrected wording before any goes live.
            returned = list(
                Translation.objects.filter(version=self).exclude(
                    status=Translation.Status.DRAFT
                )
            )
            # The one sanctioned change to a wording put live, so it goes round
            # the guard on the default manager.
            Translation._base_manager.filter(
                pk__in=[row.pk for row in returned]
            ).update(
                status=Translation.Status.DRAFT,
                html="",
                published_at=None,
                publisher=None,
                publisher_subject="",
            )
            self.status = self.Status.DRAFT
            self.save(update_fields=["status"])
            # Last, as in publish(), so a rollback discards them all.
            for row in returned:
                row.refresh_from_db()
                transaction.on_commit(
                    partial(
                        translation_returned_to_draft.send_robust,
                        sender=Translation,
                        translation=row,
                        by=by,
                    )
                )
            transaction.on_commit(
                partial(
                    version_returned_to_draft.send_robust,
                    sender=Version,
                    version=self,
                    by=by,
                )
            )

    def publish(self, publisher: "AbstractBaseUser | None" = None) -> None:
        """Make this draft or pending version the version in force.

        Whichever version held it is superseded.

        Every refusal comes before anything about this row or the document is
        touched. Once the publication commits, ``version_published`` is sent,
        and a receiver that raises cannot undo it
        (docs/adr/0016-a-publication-is-announced-after-it-commits-and-no-receiver-can-undo-it.md).

        Args:
            publisher: The account putting it in force, kept on the version and
                frozen with the wording. ``None`` records nobody.

        Raises:
            PublishError: The version is neither a draft nor pending, its rendered
                output is empty, or it says exactly what the version in force says,
                or another publication of the document committed first.
            IntegrityError: Writing the publication failed for any other reason.
            OperationalError: Writing the publication failed for any other reason.
        """
        if self.status not in self.UNPUBLISHED:
            raise PublishError(_("This version has already been published."))

        html = render_markdown(self.markdown)
        if not html.strip():
            raise PublishError(_("Publishing this would produce no output."))
        # Before anything about this version changes, so an unsaved publisher
        # is refused with the draft left exactly as it was.
        publisher_subject = (
            "" if publisher is None else Acceptance.subject_of(publisher)
        )

        try:
            self.put_in_force(html, publisher, publisher_subject)
        except (IntegrityError, OperationalError) as failure:
            # The transaction rolled back, so this instance goes back to what
            # the database holds and can be published again.
            self.refresh_from_db(
                fields=[
                    "status",
                    "number",
                    "published_at",
                    "html",
                    "publisher",
                    "publisher_subject",
                ]
            )
            if not is_simultaneous_write(failure):
                raise
            raise PublishError(
                _("Somebody else published this document just now. Try again.")
            ) from failure

    def put_in_force(
        self, html: str, publisher: "AbstractBaseUser | None", publisher_subject: str
    ) -> None:
        """Write the publication under the document's lock.

        Args:
            html: The wording rendered at publication.
            publisher: The account putting it in force, or ``None``.
            publisher_subject: The publisher's identifier as text, or ``""``.

        Raises:
            PublishError: The version is no longer unpublished, or says exactly what
                the version in force says.
        """
        with transaction.atomic():
            # MySQL and MariaDB silently omit the partial unique index (models.W036),
            # so there this lock alone holds one current version per document
            # (docs/adr/0005-one-version-in-force-is-held-by-two-mechanisms.md).
            document = Document.objects.select_for_update().get(pk=self.document_id)
            # Under the lock, ask the row rather than this instance: the check above
            # read a copy that is stale if a second process published first.
            stored = self.stored_row()
            if stored is None or stored["status"] not in self.UNPUBLISHED:
                raise PublishError(_("This version is no longer a draft."))
            self.refuse_if_changed_since_read(stored)
            # Under the same lock, because a draft that duplicates today's version in
            # force stops being a duplicate once somebody publishes another one.
            current = document.versions.current().first()
            if current is not None and same_wording(self.markdown, current.markdown):
                raise PublishError(
                    _("This says exactly what the version in force already says.")
                )
            # The one move of standing an update makes, so it goes round the guard
            # on the default manager.
            Version._base_manager.filter(
                document=document, status=self.Status.CURRENT
            ).update(status=self.Status.SUPERSEDED)
            if current is not None:
                current.status = self.Status.SUPERSEDED
            self.html = html
            self.status = self.Status.CURRENT
            self.published_at = timezone.now()
            # The site's year, whichever time zone is active for the person
            # publishing (ADR 0018), and counted under the lock, so two
            # publications cannot take the same place in it.
            year = (
                timezone.localdate(self.published_at, timezone.get_default_timezone())
                if timezone.is_aware(self.published_at)
                else self.published_at.date()
            ).year
            published_this_year = document.versions.filter(
                number__startswith=f"{year}."
            ).count()
            self.number = f"{year}.{published_this_year + 1}"
            self.publisher = cast(Any, publisher)
            self.publisher_subject = publisher_subject
            self.save(
                update_fields=[
                    "status",
                    "number",
                    "published_at",
                    "html",
                    "publisher",
                    "publisher_subject",
                ]
            )
            # Last, so nothing above can raise after it is registered, and
            # inside the block, so a rollback discards it. send_robust logs a
            # failing receiver and carries on: the publication stands.
            transaction.on_commit(
                partial(
                    version_published.send_robust,
                    sender=Version,
                    version=self,
                    publisher=publisher,
                    replaced=current,
                )
            )

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Refuse a save that changes a frozen field on a published row.

        A frozen field of a held row that differs, or a save that moves the
        version's standing in a way only publishing, locking and returning it to
        a draft ever do, raises ``PublishedVersionError``.

        Args:
            *args: Passed on to ``Model.save()``.
            **kwargs: Passed on to ``Model.save()``.
        """
        stored = self.stored_row()
        if stored is not None:
            self.refuse_if_published_wording_changed(stored)
            update_fields = kwargs.get("update_fields")
            if update_fields is None or "status" in update_fields:
                self.refuse_if_status_moved_wrongly(stored)
        super().save(*args, **kwargs)

    def refuse_if_status_moved_wrongly(self, stored: dict) -> None:
        """Refuse a save that moves the version's standing where no method does.

        Args:
            stored: The row as ``stored_row()`` returned it.

        Raises:
            PublishedVersionError: The standing differs from the stored one and
                the move is not locking a draft, returning a pending version to
                a draft, or publishing a draft or a pending version.
        """
        if stored["status"] != self.status and (
            (stored["status"], self.status) not in self.STATUS_MOVES
        ):
            raise PublishedVersionError(
                _(
                    "A version's standing changes only when it is locked for "
                    "translation, returned to a draft or published."
                )
            )

    def refuse_if_published_wording_changed(self, stored: dict) -> None:
        """Refuse a ``save()`` that changes a frozen field on a frozen row.

        A published row is held by ``PUBLISHED_FROZEN_FIELDS``, a pending one by
        ``PENDING_FROZEN_FIELDS``. Compares against the stored row rather than
        this instance's own history, so the check survives ``refresh_from_db``,
        deferred loading and an instance built by a third party.

        Args:
            stored: The row as ``stored_row()`` returned it.

        Raises:
            PublishedVersionError: The row is frozen and a frozen field differs.
        """
        if stored["status"] == self.Status.DRAFT:
            return
        if stored["status"] == self.Status.PENDING:
            attnames = self.pending_frozen_attnames()
            message = _(
                "A version locked for translation cannot have its wording changed."
            )
        else:
            attnames = [field.attname for field in self.frozen_fields()]
            message = _(
                "A published version's wording and publisher cannot be changed."
            )
        if any(stored[attname] != getattr(self, attname) for attname in attnames):
            raise PublishedVersionError(message)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        """Refuse deleting a published version.

        The row is asked for, under a lock, not this instance: one read before
        somebody published it still says it is a draft.

        Args:
            *args: Passed on to ``Model.delete()``.
            **kwargs: Passed on to ``Model.delete()``.

        Returns:
            The number of rows deleted, in all and for each model.

        Raises:
            PublishedVersionError: The version is published.
        """
        with transaction.atomic():
            stored = (
                Version.objects.select_for_update()
                .filter(pk=self.pk)
                .values("status")
                .first()
            )
            published = (self.Status.CURRENT, self.Status.SUPERSEDED)
            if self.is_published or (stored and stored["status"] in published):
                raise PublishedVersionError(_("A published version cannot be deleted."))
            return super().delete(*args, **kwargs)


TRANSLATION_FROZEN_FIELDS = (
    "version",
    "language",
    "markdown",
    "summary",
    "html",
    "published_at",
    "publisher",
    "publisher_subject",
)


class TranslationQuerySet(HeldRowsQuerySet):
    """Refuses every route that would change or delete a wording that has been live.

    A row is held once it is not a draft, whatever its version's status. Every
    guard names ``Translation`` rather than ``self.model``, so a historical
    model in a migration is refused the same way
    (docs/adr/0004-migrations-are-the-one-route-immutability-cannot-close.md).
    """

    def frozen(self) -> "TranslationQuerySet":
        """Narrow to the wordings that can no longer change.

        Discarding a pending version deletes the wordings put live on it
        (FS-015 FR-006). That is the one route that removes a live wording, and
        it works because Django's cascade deletes through its own collector and
        never calls this queryset's ``delete()``. A later guard that closed
        that route would break discarding.

        Returns:
            The rows that are not drafts, whatever their version's status.
        """
        return self.exclude(status=Translation.Status.DRAFT)

    refusal = PublishedTranslationError
    delete_message: Any = _("A wording that has been live cannot be deleted.")

    def guards(self) -> "list[tuple[models.QuerySet, set[str], Any]]":
        """Hold every frozen row by its frozen fields."""
        return [
            (
                self.frozen(),
                Translation.frozen_field_keys(),
                _("A wording that has been live cannot be changed."),
            )
        ]

    def held(self) -> "models.QuerySet":
        """Hold every frozen row against a delete."""
        return self.frozen()

    def live(self) -> "TranslationQuerySet":
        """Narrow to the wordings a reader is served.

        Returns:
            The current rows of published versions. A current row of a pending
            version is not live until the version is published.
        """
        return self.filter(
            status=Translation.Status.CURRENT,
            version__status__in=[Version.Status.CURRENT, Version.Status.SUPERSEDED],
        )

    def for_reader(self, candidates: Iterable[str]) -> "TranslationQuerySet":
        """Narrow to the wordings that can serve a reader.

        Args:
            candidates: The language codes that can serve the reader, as
                ``ReaderLanguage.candidates`` gives them.

        Returns:
            The live wordings in those languages. Which of several wordings of
            one version is best is the reader's language to say.
        """
        return self.live().filter(language__in=list(candidates))

    def with_replaced_at(self) -> "TranslationQuerySet":
        """Annotate ``replaced_at``: when the next wording took over.

        It is the ``published_at`` of the earliest wording of the same version
        and language put live after this one, and ``None`` for the current
        wording and for drafts. One query however many rows are read.

        Returns:
            The queryset with ``replaced_at`` annotated.
        """
        later = Translation.objects.filter(
            version=models.OuterRef("version"),
            language=models.OuterRef("language"),
            published_at__gt=models.OuterRef("published_at"),
        ).order_by("published_at")
        return self.annotate(
            replaced_at=models.Subquery(later.values("published_at")[:1])
        )


class TranslationManager(models.Manager):
    """Gives a historical model in a migration the same guards.

    ``TranslationQuerySet``'s methods are forwarded explicitly
    (docs/adr/0006-version-manager-forwards-queryset-methods-explicitly.md).
    """

    use_in_migrations = True

    def get_queryset(self) -> TranslationQuerySet:
        """Return a ``TranslationQuerySet``."""
        return TranslationQuerySet(self.model, using=self._db)

    def frozen(self) -> TranslationQuerySet:
        """Return the wordings that can no longer change.

        Returns:
            The result of ``TranslationQuerySet.frozen``.
        """
        return self.get_queryset().frozen()

    def live(self) -> TranslationQuerySet:
        """Return the wordings a reader is served.

        Returns:
            The result of ``TranslationQuerySet.live``.
        """
        return self.get_queryset().live()

    def for_reader(self, candidates: Iterable[str]) -> TranslationQuerySet:
        """Return the wordings that can serve a reader.

        Args:
            candidates: The language codes that can serve the reader.

        Returns:
            The result of ``TranslationQuerySet.for_reader``.
        """
        return self.get_queryset().for_reader(candidates)

    def with_replaced_at(self) -> TranslationQuerySet:
        """Return every translation annotated with when it was replaced.

        Returns:
            The result of ``TranslationQuerySet.with_replaced_at``.
        """
        return self.get_queryset().with_replaced_at()


class Translation(FrozenRow):
    """One wording of a pending or published version in one language.

    A version's own wording is taken to be in the main language. A translation
    is never the text an acceptance points at: the version is. Once a wording
    has been live it is kept as it was, and a correction is a new wording that
    replaces it.
    """

    version = models.ForeignKey(
        Version,
        verbose_name=_("version"),
        help_text=_("The version this is a translation of."),
        related_name="translations",
        on_delete=models.CASCADE,
    )
    language = models.CharField(
        _("language"),
        max_length=15,
        help_text=_(
            "The code of the language this wording is in, one of the site's "
            "languages other than its main language."
        ),
    )
    markdown = models.TextField(
        _("markdown"),
        help_text=_("The translated wording, written in Markdown."),
    )
    summary = models.TextField(
        _("summary"),
        blank=True,
        help_text=_(
            "The translated summary of what changed. Only when the version has a "
            "summary. Plain text. Optional."
        ),
    )
    html = models.TextField(
        _("html"),
        blank=True,
        help_text=_(
            "The HTML a reader is served, rendered from the markdown once, when "
            "this wording is put live. Empty for a draft."
        ),
    )

    class Status(models.TextChoices):
        """The standings of a wording."""

        DRAFT = "draft", _("Draft")
        CURRENT = "current", _("Current")
        SUPERSEDED = "superseded", _("Superseded")

    status = models.CharField(
        _("status"),
        max_length=10,
        choices=Status.choices,
        default=Status.DRAFT,
        editable=False,
        help_text=_(
            "Whether this wording is a draft, the wording currently in force for "
            "its language, or replaced by a later one."
        ),
    )
    published_at = models.DateTimeField(
        _("put live at"),
        null=True,
        blank=True,
        editable=False,
        help_text=_(
            "The moment this wording was put live. Null for a draft. A wording put "
            "live on a pending version is not shown until the version is published."
        ),
    )
    # Cleared by account removal through the plain base manager, as for Version.
    publisher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("publisher"),
        help_text=_(
            "The account that put this wording live. Empty for a draft, for a "
            "wording put live from code with nobody named, and once that account "
            "is removed."
        ),
        null=True,
        blank=True,
        editable=False,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    publisher_subject = models.CharField(
        _("publisher subject"),
        max_length=255,
        blank=True,
        default="",
        editable=False,
        db_index=True,
        help_text=_(
            "The publisher's primary key as text, written once when the wording is "
            "put live. It lets the translation say an account was since removed "
            "after the link to it is cleared. Empty when nobody was recorded."
        ),
    )

    objects = TranslationManager()

    frozen_field_names = TRANSLATION_FROZEN_FIELDS
    changed_since_read_message: Any = _("This wording has changed since it was read.")

    class Meta:
        verbose_name = _("translation")
        verbose_name_plural = _("translations")
        ordering = [
            "version",
            "language",
            models.F("published_at").asc(nulls_last=True),
            "pk",
        ]
        # Translating is a different level of trust from deciding the wording
        # of a version, so putting a translation live has a permission of its own.
        permissions = [("publish_translation", _("Can put a translation live"))]
        indexes = [
            models.Index(
                fields=["version", "language", "published_at"],
                name="translation_history_idx",
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["version", "language"],
                condition=models.Q(status="current"),
                name="one_current_translation_per_language",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    status="draft",
                    published_at__isnull=True,
                    html="",
                    publisher__isnull=True,
                    publisher_subject="",
                )
                | (
                    models.Q(status__in=["current", "superseded"])
                    & models.Q(published_at__isnull=False)
                    & ~models.Q(html="")
                ),
                name="translation_status_agrees_with_its_publication",
            ),
        ]

    def __str__(self) -> str:
        """Return the version with the language."""
        return f"{self.version} ({self.language})"

    @property
    def language_name(self) -> str:
        """Name this translation's language for a person."""
        return SiteLanguages.name(self.language)

    @property
    def is_offered(self) -> bool:
        """Whether the site still offers this translation's language."""
        return self.language in {code for code, _name in SiteLanguages.offered()}

    @property
    def is_frozen(self) -> bool:
        """Whether this wording has been live, so it can no longer change."""
        return bool(self.status != self.Status.DRAFT)

    @property
    def live_since(self):
        """When a reader could first have been served this wording.

        Returns:
            The later of the moment it was put live and the moment its version
            was published. Read from ``replaced_at`` when the queryset annotated it. ``None`` for a draft, while the version is not
            published, and for a wording replaced before the version was.
        """
        version_at = self.version.published_at
        if self.status == self.Status.DRAFT or version_at is None:
            return None
        if hasattr(self, "replaced_at"):
            replaced_at = self.replaced_at
        else:
            replaced_at = (
                Translation.objects.with_replaced_at()
                .filter(pk=self.pk)
                .values_list("replaced_at", flat=True)
                .first()
            )
        if replaced_at is not None and replaced_at <= version_at:
            return None
        # A wording that is not a draft has been put live, so it has a moment.
        return max(cast(datetime, self.published_at), version_at)

    def publish(self, publisher: "AbstractBaseUser | None" = None) -> None:
        """Put this draft wording live.

        Whichever wording was current for the version and language is
        superseded. The version and its acceptances are not touched. On a
        pending version the wording is current but is not shown until the
        version is published.

        Args:
            publisher: The account putting it live, kept with the wording.
                ``None`` records nobody.

        Raises:
            PublishError: The wording is not a draft, its version is a draft, its
                language is no longer offered, it has a summary the version lacks,
                it renders to nothing, or it says what the current wording says.
                Nothing is written.
        """
        if self.status != self.Status.DRAFT:
            raise PublishError(_("This wording has already been put live."))
        if not self.is_offered:
            raise PublishError(_("The site no longer offers this language."))
        if self.version.status == Version.Status.DRAFT:
            raise PublishError(_("A draft version cannot have a live translation."))
        if self.summary.strip() and not self.version.summary.strip():
            raise PublishError(_("The version has no summary to translate."))
        html = render_markdown(self.markdown)
        if not html.strip():
            raise PublishError(_("Putting this live would produce no output."))
        publisher_subject = (
            "" if publisher is None else Acceptance.subject_of(publisher)
        )

        with transaction.atomic():
            version = Version.objects.select_for_update().get(pk=self.version_id)
            stored = self.stored_row()
            if stored is None or stored["status"] != self.Status.DRAFT:
                raise PublishError(_("This wording is no longer a draft."))
            self.refuse_if_changed_since_read(stored)
            if version.status == Version.Status.DRAFT:
                raise PublishError(_("A draft version cannot have a live translation."))
            current = Translation.objects.filter(
                version=version, language=self.language, status=self.Status.CURRENT
            ).first()
            if (
                current is not None
                and same_wording(self.markdown, current.markdown)
                and same_wording(self.summary, current.summary)
            ):
                raise PublishError(
                    _("This says exactly what the current wording already says.")
                )
            if current is not None:
                Translation.objects.filter(pk=current.pk).update(
                    status=self.Status.SUPERSEDED
                )
                current.status = self.Status.SUPERSEDED
            self.html = html
            self.status = self.Status.CURRENT
            self.published_at = timezone.now()
            self.publisher = cast(Any, publisher)
            self.publisher_subject = publisher_subject
            self.save(
                update_fields=[
                    "status",
                    "published_at",
                    "html",
                    "publisher",
                    "publisher_subject",
                ]
            )
            # Last, as in Version.publish(), so a rollback discards it.
            transaction.on_commit(
                partial(
                    translation_published.send_robust,
                    sender=Translation,
                    translation=self,
                    publisher=publisher,
                    replaced=current,
                )
            )

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Refuse a save that changes a frozen field of a frozen row, or a new row nobody can translate.

        A frozen row whose frozen field differs raises
        ``PublishedTranslationError``. A version that is a draft, or a language
        that is not offered or is the main language, raises ``TranslationError``.

        Args:
            *args: Passed on to ``Model.save()``.
            **kwargs: Passed on to ``Model.save()``.
        """
        stored = self.stored_row()
        if stored is not None:
            self.refuse_if_live_wording_changed(stored)
        if kwargs.get("update_fields") is None and (
            stored is None
            or stored["language"] != self.language
            or stored["version_id"] != self.version_id
        ):
            self.refuse_if_untranslatable()
        super().save(*args, **kwargs)

    @classmethod
    def row_is_frozen(cls, stored: dict) -> bool:
        """Say whether a stored row can no longer change.

        Args:
            stored: The row as ``stored_row()`` returned it.

        Returns:
            ``True`` when it is not a draft.
        """
        return bool(stored["status"] != cls.Status.DRAFT)

    def refuse_if_live_wording_changed(self, stored: dict) -> None:
        """Refuse a ``save()`` that changes a frozen field of a frozen row.

        Args:
            stored: The row as ``stored_row()`` returned it.

        Raises:
            PublishedTranslationError: The row is frozen and a frozen field differs.
        """
        if not self.row_is_frozen(stored):
            return
        if any(
            stored[field.attname] != getattr(self, field.attname)
            for field in self.frozen_fields()
        ):
            raise PublishedTranslationError(
                _("A wording that has been live cannot be changed.")
            )

    def refuse_if_untranslatable(self) -> None:
        """Refuse a version nobody can translate yet, and a language not offered.

        Raises:
            TranslationError: The version is a draft, the language is not offered,
                or it is the main language.
        """
        if self.version.status == Version.Status.DRAFT:
            raise TranslationError(
                _(
                    "A draft version cannot be translated. Lock it for translation first."
                )
            )
        if self.language == SiteLanguages.main():
            raise TranslationError(
                _("The version's own wording is in the main language.")
            )
        if self.language not in {code for code, _name in SiteLanguages.offered()}:
            raise TranslationError(_("The site does not offer this language."))

    def delete(self, *args, **kwargs):
        """Refuse deleting a wording that has been live."""
        stored = self.stored_row()
        if stored is not None and self.row_is_frozen(stored):
            raise PublishedTranslationError(
                _("A wording that has been live cannot be deleted.")
            )
        return super().delete(*args, **kwargs)


def keep_or_remove_acceptances(
    collector: Collector, field: models.Field, sub_objs: Any, using: str
) -> None:
    """Keep or remove a removed account's acceptances, as the setting says.

    The ``on_delete`` callable on ``Acceptance.user``. It reads
    ``acceptances_survive_account_removal()`` when a delete runs and delegates
    to ``SET_NULL`` or ``CASCADE``, so the setting is read at delete time
    rather than baked in when the model class was built
    (docs/adr/0008-an-acceptance-outlives-the-account-it-names.md).

    ``Acceptance.user`` stays ``null=True`` even though this callable is not
    literally ``SET_NULL``: ``ForeignKey._check_on_delete`` compares
    ``on_delete == SET_NULL`` by identity, so it does not recognise a
    callable that only delegates to ``SET_NULL`` and will not flag a missing
    ``null=True`` the way it would for the real thing.

    This callable is not given the ``lazy_sub_objs`` attribute Django's own
    ``SET_NULL`` carries. Two things together would route the resulting field
    update into ``AcceptanceQuerySet.update()`` and have account removal
    refused: that attribute, which leaves ``sub_objs`` unevaluated so the
    collector updates through the queryset rather than a raw ``UpdateQuery``,
    and ``Meta.base_manager_name`` naming ``AcceptanceManager``, which is what
    would put the guarded queryset in the collector's path at all. Neither is
    present, and neither alone does anything — the pair is what a later change
    has to avoid recreating.

    Args:
        collector: Django's deletion collector.
        field: The ``Acceptance.user`` field.
        sub_objs: The acceptances naming the account being removed.
        using: The database alias.
    """
    if acceptances_survive_account_removal():
        models.SET_NULL(collector, field, sub_objs, using)
    else:
        models.CASCADE(collector, field, sub_objs, using)


@dataclasses.dataclass(frozen=True)
class TranslationShown:
    """The translation notice and language a person was shown when they accepted.

    Passed to ``Acceptance.objects.record()`` and ``record_many()`` so the
    acceptance keeps, as plain text, the notice that told the person the text
    was a translation and that the original governs. The notice is text rather
    than a key into the translation catalogue because the catalogue can be
    reworded later.

    Attributes:
        notice: The words shown, once for the whole page.
        language: The language of the translation shown, for a version that
            has no language of its own in ``languages``.
        languages: The language of the translation shown for a version's own
            text, by the version's primary key.
    """

    notice: str
    language: str
    languages: dict[int, str] = dataclasses.field(default_factory=dict)

    def __post_init__(self) -> None:
        """Refuse an empty notice or language.

        Raises:
            RecordError: The notice or a language is empty, which an
                acceptance cannot hold one without the other.
        """
        if not self.notice or not self.language or not all(self.languages.values()):
            raise RecordError(
                _("A translation shown needs both its notice and its language.")
            )

    def language_for(self, version_id: int) -> str:
        """Return the language of the translation shown for a version.

        Args:
            version_id: The primary key of the version accepted.

        Returns:
            The version's own language, else the language of the page.
        """
        return self.languages.get(version_id, self.language)


class AcceptanceQuerySet(models.QuerySet):
    """Refuses every route that would change or delete a recorded acceptance (Article XI)."""

    def update(self, **kwargs) -> int:
        """Refuse every update."""
        # Refused outright: a check-then-update guard would write to a record
        # committed between the two statements.
        raise RecordedAcceptanceError(
            _("An acceptance cannot be changed once it is recorded.")
        )

    def delete(self):
        """Refuse every delete."""
        raise RecordedAcceptanceError(_("An acceptance cannot be deleted."))

    def bulk_create(self, objs: Iterable[Any], *args: Any, **kwargs: Any) -> list:
        """Refuse a batch naming a notice, a draft or the wrong person.

        ``bulk_create()`` never calls ``save()``, so ``Acceptance.save()``'s
        refusals would not reach it. A row with no ``subject`` takes its user's.
        A version in the batch that belongs to a notice or has never been
        published, or a ``subject`` that is not its ``user``'s, raises
        ``RecordError``.

        Args:
            objs: The acceptances to write.
            *args: Passed on to ``bulk_create()``.
            **kwargs: Passed on to ``bulk_create()``.

        Returns:
            The acceptances written.

        Raises:
            RecordedAcceptanceError: The batch is an upsert, which would rewrite a
                recorded acceptance.
        """
        if kwargs.get("update_conflicts"):
            raise RecordedAcceptanceError(
                _("An acceptance cannot be changed once it is recorded.")
            )
        objs = list(objs)
        # A migration's historical model is a separate class whose schema may
        # predate the kind; like the other model-level guards, this one is not
        # its to apply (docs/adr/0004-migrations-are-the-one-route-immutability-cannot-close.md).
        if issubclass(self.model, Acceptance):
            version_ids = [obj.version_id for obj in objs]
            Acceptance.refuse_if_notice(version_ids)
            Acceptance.refuse_if_unpublished(version_ids)
            for obj in objs:
                obj.settle_subject()
        return super().bulk_create(objs, *args, **kwargs)

    def for_subject(self, subject: str) -> "AcceptanceQuerySet":
        """Narrow to one person's records.

        Args:
            subject: The identifier that survives the person's account being
                removed, as ``Acceptance.subject_of()`` derives it.

        Returns:
            That person's acceptances.
        """
        return self.filter(subject=subject)

    def of_agreed_documents(self) -> "AcceptanceQuerySet":
        """Narrow to acceptances of documents people agree to.

        Each acceptance comes with its version and document loaded, ordered by
        the document's name, then by publication, newest first. A notice is
        left out by its kind, so its acceptances return if it is made a
        document people agree to again.

        Returns:
            The acceptances, with ``version`` and ``version.document`` loaded.
        """
        return (
            self.filter(version__document__kind=Document.Kind.AGREED)
            .select_related("version__document")
            .order_by("version__document__name", "-version__published_at")
        )


class AcceptanceManager(models.Manager["Acceptance"]):
    """Where an acceptance is written — see ``record()``.

    Gives a historical model in a migration the same guards
    (docs/adr/0004-migrations-are-the-one-route-immutability-cannot-close.md),
    and forwards its queryset's methods explicitly for the reason
    docs/adr/0006-version-manager-forwards-queryset-methods-explicitly.md gives.
    """

    use_in_migrations = True

    def get_queryset(self) -> AcceptanceQuerySet:
        """Return an ``AcceptanceQuerySet``."""
        return AcceptanceQuerySet(self.model, using=self._db)

    def for_subject(self, subject: str) -> AcceptanceQuerySet:
        """Return one person's records.

        Args:
            subject: The identifier ``Acceptance.subject_of()`` derives.

        Returns:
            The result of ``AcceptanceQuerySet.for_subject``.
        """
        return self.get_queryset().for_subject(subject)

    def of_agreed_documents(self) -> AcceptanceQuerySet:
        """Return the acceptances of documents people agree to.

        Returns:
            The result of ``AcceptanceQuerySet.of_agreed_documents``.
        """
        return self.get_queryset().of_agreed_documents()

    def for_person(self, user: "AbstractBaseUser") -> AcceptanceQuerySet:
        """Return a person's acceptances, in the order they happened.

        Args:
            user: The account whose acceptances to return.

        Returns:
            The acceptances recorded under the identifier ``record()`` writes.
            None for a visitor who is not signed in.
        """
        if user.pk is None:
            return self.get_queryset().none()
        return self.for_subject(Acceptance.subject_of(user))

    @staticmethod
    def connecting_address(request: "HttpRequest | None") -> "str | None":
        """Return the address to keep on an acceptance made from ``request``.

        Args:
            request: The current request, or ``None`` when there is none.

        Returns:
            ``REMOTE_ADDR`` when ``MVP_COMPLIANCE_RECORD_IP_ADDRESS`` is on, a
            request was given and the value is an IP address, otherwise
            ``None``. A scoped IPv6 address, an empty value or a Unix-socket
            placeholder is not stored: PostgreSQL's ``inet`` column refuses
            them and nobody could then record an acceptance.
        """
        if request is None or not record_ip_address():
            return None
        # Never a forwarded header: the client sets it, so the person the
        # evidence is about could fill it in
        # (docs/adr/0010-the-package-reads-remote-addr-and-no-forwarded-header.md).
        address: str | None = request.META.get("REMOTE_ADDR")
        # A scoped IPv6 address passes Django's validator, and PostgreSQL's
        # ``inet`` refuses it.
        if address is None or "%" in address:
            return None
        try:
            validate_ipv46_address(address)
        except ValidationError:
            return None
        return address

    def record(
        self,
        user: "AbstractBaseUser",
        version: Version,
        request: "HttpRequest | None" = None,
        shown: TranslationShown | None = None,
    ) -> "Acceptance":
        """Record ``user``'s acceptance of ``version``.

        Recording the same person's acceptance of the same version again,
        including when two attempts race, returns the record that already
        exists. An existing record is returned untouched, so turning the IP
        address setting on or off never changes what an earlier record holds.

        Args:
            user: The account accepting.
            version: The published version accepted.
            request: The current request. Read only when
                ``MVP_COMPLIANCE_RECORD_IP_ADDRESS`` is on, and only for
                ``REMOTE_ADDR`` on a record being created.
            shown: The translation notice and language the person was shown,
                kept with a record being created. ``None`` when the page
                showed the original.

        Returns:
            The acceptance, newly created or already recorded.

        Raises:
            RecordError: ``version`` has never been published or belongs to a
                notice, or ``user`` has not been saved.
        """
        if not version.is_published:
            raise RecordError(
                _(
                    "Cannot record an acceptance of a version that has never been published."
                )
            )
        # Before get_or_create(), which would return an acceptance recorded before
        # the document became a notice as though it had just been made.
        Acceptance.refuse_if_notice([version.pk])
        ip_address = self.connecting_address(request)
        subject = Acceptance.subject_of(user)
        return self.get_or_create(
            subject=subject,
            version=version,
            defaults=self.fields_of(user, version, timezone.now(), ip_address, shown),
        )[0]

    @staticmethod
    def fields_of(
        user: "AbstractBaseUser",
        version: Version,
        accepted_at: datetime,
        ip_address: str | None,
        shown: TranslationShown | None = None,
    ) -> dict:
        """Say what a new acceptance holds, the one place both routes read it from.

        Args:
            user: The account accepting.
            version: The published version accepted.
            accepted_at: The moment it is recorded.
            ip_address: The address to keep, or ``None``.
            shown: What the person was shown, or ``None`` for the original.

        Returns:
            The fields of the row, ``subject`` derived from ``user``, and the
            language and notice of ``shown`` for this version (both blank when
            ``shown`` is ``None``).
        """
        return {
            "user": user,
            "subject": Acceptance.subject_of(user),
            "version": version,
            "accepted_at": accepted_at,
            "ip_address": ip_address,
            "language": shown.language_for(version.pk) if shown else "",
            "translation_notice": shown.notice if shown else "",
        }

    def record_many(
        self,
        user: "AbstractBaseUser",
        versions: Sequence[Version],
        request: "HttpRequest | None" = None,
        shown: TranslationShown | None = None,
    ) -> list["Acceptance"]:
        """Record ``user``'s acceptance of every version in ``versions``, in one write.

        The same guarantees as ``record()`` for each version, at a cost that
        does not grow with the number of versions: a version already accepted
        is passed over and its record left as it is, and one refused version
        means nothing in the batch is written. Unlike ``record()`` it sends no
        ``save`` signals, and it needs a database that can ignore conflicts,
        which rules out Oracle.

        Args:
            user: The account accepting.
            versions: The published versions accepted.
            request: The current request. Read only when
                ``MVP_COMPLIANCE_RECORD_IP_ADDRESS`` is on, and only for
                ``REMOTE_ADDR``.
            shown: The translation notice and language the person was shown,
                kept with each record being created, the language for each
                version as ``TranslationShown.language_for()`` gives it. ``None`` when
                the page showed the original.

        Returns:
            The acceptances of ``user`` for these versions as the database holds
            them afterwards, read back. A version missing from them was not
            recorded: MySQL and MariaDB turn more than a duplicate into a
            warning when conflicts are ignored.

        Raises:
            RecordError: A version has never been published or belongs to a
                notice, or ``user`` has not been saved.
        """
        versions = list(versions)
        if not all(version.is_published for version in versions):
            raise RecordError(
                _(
                    "Cannot record an acceptance of a version that has never been "
                    "published."
                )
            )
        ip_address = self.connecting_address(request)
        accepted_at = timezone.now()
        self.get_queryset().bulk_create(
            [
                Acceptance(
                    **self.fields_of(user, version, accepted_at, ip_address, shown)
                )
                for version in versions
            ],
            ignore_conflicts=True,
        )
        return list(self.for_person(user).filter(version__in=[v.pk for v in versions]))


class Acceptance(models.Model):
    """The record that one person accepted one published version, at one moment.

    Once written, this record is finished: nothing in this package will ever
    change it or delete it.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("user"),
        help_text=_(
            "The account that accepted this version, at the time it accepted "
            "it. Null only ever means the account has since been removed — "
            "never that the acceptor was unknown."
        ),
        null=True,
        blank=True,
        on_delete=keep_or_remove_acceptances,
        related_name="compliance_acceptances",
    )
    subject = models.CharField(
        _("subject"),
        max_length=255,
        editable=False,
        help_text=_(
            "The accepted user's primary key, held as text and written once, "
            "when this record is made. The `user` foreign key is cleared when "
            "that account is removed, so without this field the record could "
            "no longer say whose it is or be found among that person's others."
        ),
    )
    version = models.ForeignKey(
        Version,
        verbose_name=_("version"),
        help_text=_(
            "The published version this acceptance names. Never a draft — "
            "recording an acceptance of one is refused."
        ),
        on_delete=models.PROTECT,
        related_name="acceptances",
    )
    accepted_at = models.DateTimeField(
        _("accepted at"),
        editable=False,
        db_index=True,
        help_text=_(
            "The moment this acceptance was recorded. Set once, when the "
            "record is made, and never rewritten."
        ),
    )
    ip_address = models.GenericIPAddressField(
        _("IP address"),
        null=True,
        blank=True,
        help_text=_(
            "The address the request came from when this acceptance was "
            "recorded. Held only when the host project has turned that on and "
            "supplied the request — personal data about someone who did not "
            "ask for it to be kept, so it is the host project's decision."
        ),
    )
    language = models.CharField(
        _("language shown"),
        max_length=15,
        blank=True,
        default="",
        editable=False,
        help_text=_(
            "The code of the language of the translation the person was shown "
            "when they accepted, for example de. Empty when they were shown the "
            "original. Kept so the wording they read can be found later; set "
            "once, when this record is made."
        ),
    )
    translation_notice = models.TextField(
        _("translation notice shown"),
        blank=True,
        default="",
        editable=False,
        help_text=_(
            "The words the person was shown, telling them the text was a "
            "translation and that the original governs, as they read them. "
            "Kept as text because the wording of the notice can change later. "
            "Empty when they were shown the original; set once, when this "
            "record is made."
        ),
    )

    objects = AcceptanceManager()

    class Meta:
        verbose_name = _("acceptance")
        verbose_name_plural = _("acceptances")
        ordering = ["accepted_at", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["subject", "version"],
                # Over `subject` rather than `user`, which is cleared when the
                # account is removed and would stop the constraint holding.
                name="one_acceptance_per_person_per_version",
            ),
            models.CheckConstraint(
                # A language is kept with its notice or not at all.
                condition=models.Q(language="", translation_notice="")
                | (~models.Q(language="") & ~models.Q(translation_notice="")),
                name="acceptance_language_with_its_notice",
            ),
        ]

    def __str__(self) -> str:
        """Return who accepted which version, by its key, reading nothing more."""
        return f"{self.subject} accepted version id {self.version_id}"

    @staticmethod
    def subject_of(user: "AbstractBaseUser") -> str:
        """Return the identifier ``record()`` writes and every lookup reads back.

        The single place the identifier is derived, so writing and reading
        cannot disagree about what identifies a person. A version's publisher
        is identified the same way.

        Args:
            user: A saved account.

        Returns:
            The account's primary key as text.

        Raises:
            RecordError: ``user`` has not been saved.
        """
        if user.pk is None:
            raise RecordError(
                _(
                    "Cannot record an acceptance or a publisher for a user "
                    "with no primary key."
                )
            )
        return str(user.pk)

    @staticmethod
    def refuse_if_notice(version_ids: Iterable[int]) -> None:
        """Refuse an acceptance of any version of a notice.

        Asks the database rather than a loaded ``version.document``, so a
        document instance read before its kind changed cannot let one through.
        One query whatever the number of versions.

        Args:
            version_ids: The primary keys of the versions being accepted.

        Raises:
            RecordError: One of them belongs to a notice.
        """
        if Version.objects.filter(
            pk__in=version_ids, document__kind=Document.Kind.NOTICE
        ).exists():
            raise RecordError(
                _(
                    "Cannot record an acceptance of a notice. A notice is "
                    "published to be read, and nobody agrees to it."
                )
            )

    @staticmethod
    def refuse_if_unpublished(version_ids: Iterable[int]) -> None:
        """Refuse an acceptance of any version that has never been published.

        Asks the database rather than a loaded version, as ``refuse_if_notice``
        does. A draft could otherwise be published later with different wording
        from what was agreed, or never be discarded because of ``PROTECT``.

        Args:
            version_ids: The primary keys of the versions being accepted.

        Raises:
            RecordError: One of them is a draft or pending.
        """
        if Version.objects.filter(
            pk__in=version_ids, status__in=Version.UNPUBLISHED
        ).exists():
            raise RecordError(
                _(
                    "Cannot record an acceptance of a version that has never been "
                    "published."
                )
            )

    def settle_subject(self) -> None:
        """Fill ``subject`` from ``user`` when blank, and refuse one that disagrees.

        Every way of reading acceptances goes by ``subject``, so a row filed under
        another person, or under nobody, is never found again.

        Raises:
            RecordError: ``subject`` is not the primary key of ``user``, or there
                is neither.
        """
        if self.user_id is None:
            if not self.subject:
                raise RecordError(_("An acceptance needs a user or a subject."))
            return
        if not self.subject:
            self.subject = str(self.user_id)
        elif self.subject != str(self.user_id):
            raise RecordError(_("An acceptance's subject must be its user's."))

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Refuse saving a recorded acceptance, or one of a notice or a draft.

        A new row with no ``subject`` takes its user's, and one whose ``subject``
        names somebody else is refused. A version that belongs to a notice or
        has never been published, or a ``subject`` that is not the ``user``'s,
        raises ``RecordError``.

        Args:
            *args: Passed on to ``Model.save()``.
            **kwargs: Passed on to ``Model.save()``.

        Raises:
            RecordedAcceptanceError: The acceptance is already recorded.
        """
        if self.pk is not None and Acceptance.objects.filter(pk=self.pk).exists():
            raise RecordedAcceptanceError(
                _("An acceptance cannot be changed once it is recorded.")
            )
        self.refuse_if_notice([self.version_id])
        self.refuse_if_unpublished([self.version_id])
        self.settle_subject()
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        """Refuse every delete."""
        raise RecordedAcceptanceError(_("An acceptance cannot be deleted."))


class Disclosure(Acceptance):
    """Names the act of producing everything held about a person.

    Carries no table of its own — a proxy of :class:`Acceptance` with no
    fields added. It exists for three things a ``ModelAdmin`` needs and this
    package has nowhere else to put: an entry in the admin index, an address,
    and a permission of its own
    (docs/adr/0011-producing-what-is-held-is-an-admin-page-behind-its-own-permission.md).
    Registering ``Acceptance`` itself would hand everyone holding
    ``view_acceptance`` a changelist of every person's consent history,
    which is the risk this permission exists to close.
    """

    class Meta:
        proxy = True
        verbose_name = _("disclosure")
        verbose_name_plural = _("everything held about a person")
        permissions = [
            ("produce_disclosure", _("Can produce everything held about a person"))
        ]
