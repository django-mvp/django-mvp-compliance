"""What a project declares it holds about a person, and how it is read.

A project lists dotted paths to ``PersonalData`` subclasses in
``MVP_COMPLIANCE_PERSONAL_DATA``. Each one is a kind of record the project
holds about a person. Reading a kind for one user gives a section.
"""

import json
import logging
import os
import shutil
import zipfile
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, replace
from datetime import date, datetime
from typing import IO, Any

from django.contrib.auth.models import AbstractBaseUser
from django.contrib.staticfiles import finders
from django.core.exceptions import ImproperlyConfigured
from django.core.serializers.json import DjangoJSONEncoder
from django.core.signals import setting_changed
from django.db import models
from django.db.models.fields.files import FieldFile
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.functional import Promise
from django.utils.module_loading import import_string
from django.utils.text import get_valid_filename
from django.utils.translation import gettext_lazy as _
from mvp.config import MVP_CONFIG

from mvp_compliance import records
from mvp_compliance.conf import personal_data_paths, site_local_time
from mvp_compliance.exceptions import PersonalDataError
from mvp_compliance.models import Acceptance

logger = logging.getLogger(__name__)

#: The load failures ``deletion_offered()`` has already logged in this process.
logged_failures: set[str] = set()

#: The key of the package's own section, always the copy's last.
AGREEMENTS = "agreements"


@dataclass(frozen=True)
class CopiedFile:
    """A file a copy holds, and where in the copy it is placed.

    Attributes:
        path: Where the file sits inside the copy, ``files/<key>/<pk>/<name>``.
        name: The file's base name, as the person knows it.
        field_file: The stored file, opened only when the copy is written.
    """

    path: str
    name: str
    field_file: FieldFile


@dataclass(frozen=True)
class Shown:
    """A value stored one way and shown to a person another.

    ``data.json`` holds ``value``, which does not change with the person's
    language. The readable page shows ``text``.

    Attributes:
        value: What is stored: a choice's value, or a related row's key.
        text: What a person reads: a choice's label, or the related row's text.
    """

    value: Any
    text: Any


@dataclass(frozen=True)
class PersonalDataSection:
    """One kind's records about one person.

    Attributes:
        key: The kind's key: its anchor in the copy and its folder for files.
        heading: What the section is called.
        columns: ``(name, label)`` for each field, in order.
        rows: One tuple of values per record, in the order of ``columns``.
        description: A sentence saying what is in it.
        single: Whether a person has one record of the kind, not a list.
        template_name: The template that draws the section, or ``None`` for
            the standard table.
        kind: The dotted path of the kind that produced it, set when a copy
            collects it and used to name the kind when it fails.
    """

    key: str
    heading: str | Promise
    columns: tuple[tuple[str, str | Promise], ...]
    rows: tuple[tuple[Any, ...], ...]
    description: str | Promise = ""
    single: bool = False
    template_name: str | None = None
    kind: str = ""


class PersonalData:
    """A kind of record the project holds about a person.

    Subclass it, name a ``model`` and its ``fields``, and say whose rows are
    whose in ``get_queryset``. Override ``collect`` for data that is not one
    queryset.

    Attributes:
        DELETE: The ``erasure`` that deletes the rows ``get_queryset`` returns
            for the person.
        WITH_ACCOUNT: The ``erasure`` for rows the account's own deletion
            removes, so nothing more is done.
        heading: What the kind is called to the person.
        description: A sentence saying what the kind holds.
        model: The model the rows come from.
        fields: The model's field names to include, in order. A ``FileField``
            named here puts its file in the copy.
        single: Whether a person has one record of the kind, not a list.
        template_name: A template that draws the kind in the readable copy in
            place of the standard table.
        erasure: How a person's records of the kind are deleted: ``DELETE``
            to delete what ``get_queryset`` returns, ``WITH_ACCOUNT`` when the
            account's own deletion removes them. ``None`` leaves it to an
            override of ``erase``.
    """

    DELETE = "delete"
    WITH_ACCOUNT = "with-account"

    heading: str | Promise = ""
    description: str | Promise = ""
    model: type[models.Model] | None = None
    fields: Sequence[str] = ()
    single: bool = False
    template_name: str | None = None
    erasure: str | None = None

    @property
    def key(self) -> str:
        """The kind's key: the class name in lower case unless a subclass sets one."""
        return type(self).__name__.lower()

    def get_queryset(self, user: AbstractBaseUser) -> models.QuerySet:
        """Return the rows the project holds about ``user``.

        Args:
            user: The person whose rows are wanted.

        Returns:
            The queryset, in the order the rows are to appear.

        Raises:
            NotImplementedError: Always, until a subclass overrides it. Which
                field points at the person is the project's knowledge.
        """
        raise NotImplementedError(
            f"{type(self).__name__} must say whose rows are whose in get_queryset()."
        )

    @property
    def says_how_erased(self) -> bool:
        """Whether the kind sets ``erasure`` or overrides ``erase``."""
        return self.erasure is not None or type(self).erase is not PersonalData.erase

    def erase(self, user: AbstractBaseUser) -> None:
        """Delete the records the kind holds about ``user``.

        Args:
            user: The person whose records are to go.

        Raises:
            NotImplementedError: When the kind neither sets ``erasure`` to a
                constant nor overrides this method.
        """
        if self.erasure == self.DELETE:
            self.get_queryset(user).delete()
        elif self.erasure != self.WITH_ACCOUNT:
            raise NotImplementedError(
                f"{type(self).__name__} must say how it is erased: set erasure "
                "or override erase()."
            )

    def collect(self, user: AbstractBaseUser) -> PersonalDataSection:
        """Read the kind's rows about ``user`` into a section.

        Args:
            user: The person whose rows are wanted.

        Returns:
            One row per record, with a value for each name in ``fields``.
        """
        queryset = self.get_queryset(user)
        fields: list[Any] = [
            self.model._meta.get_field(name)  # type: ignore[union-attr]
            for name in self.fields
        ]
        relations = [
            field.name
            for field in fields
            if field.is_relation and (field.many_to_one or field.one_to_one)
        ]
        if relations and not queryset.query.select_related:
            queryset = queryset.select_related(*relations)
        return PersonalDataSection(
            key=self.key,
            heading=self.heading,
            description=self.description,
            single=self.single,
            template_name=self.template_name,
            columns=tuple((field.name, field.verbose_name) for field in fields),
            rows=tuple(
                tuple(self.get_value(record, field) for field in fields)
                for record in queryset.iterator(chunk_size=1000)
            ),
        )

    def get_value(self, record: models.Model, field: Any) -> Any:
        """Return what ``record`` holds in ``field``, as a person reads it.

        Args:
            record: One row.
            field: The model field to read.

        Returns:
            A ``CopiedFile`` for a file, ``None`` for an empty value, a
            ``Shown`` holding the stored value and its label for a field with
            choices, or the related row's key and its ``str()`` for a relation,
            and the stored value otherwise.
        """
        value = getattr(record, field.name)
        if isinstance(field, models.FileField):
            return self.get_copied_file(record, field, value)
        if value is None or value == "":
            return None
        if field.choices:
            return Shown(value, getattr(record, f"get_{field.name}_display")())
        if field.is_relation:
            return Shown(field.value_from_object(record), str(value))
        return value

    def get_copied_file(
        self, record: models.Model, field: models.Field, field_file: FieldFile
    ) -> CopiedFile | None:
        """Place a stored file inside the copy.

        Its path is ``files/<key>/<record key>/<field name>/<file name>``, so two
        fields or two records holding files of one name never share a path, and
        a record key is made safe to use as a folder name.

        Args:
            record: The row the file belongs to.
            field: The file field the value came from.
            field_file: The row's value for the file field.

        Returns:
            The file with its path in the copy, or ``None`` when the row has no file.
        """
        if not field_file:
            return None
        name = os.path.basename(str(field_file.name))
        folder = get_valid_filename(str(record.pk)) if str(record.pk) else "_"
        return CopiedFile(
            path=f"files/{self.key}/{folder}/{field.name}/{name}",
            name=name,
            field_file=field_file,
        )


class AgreementsPersonalData(PersonalData):
    """The documents a person agreed to, which the package holds itself.

    Never declared: a copy always ends with it.
    """

    heading = _("Documents you agreed to")
    description = _(
        "Each version of this site's documents you agreed to, when you agreed, "
        "and the wording you were shown."
    )
    description_with_address = _(
        "Each version of this site's documents you agreed to, when you agreed, "
        "the address you agreed from and the wording you were shown."
    )
    description_with_language = _(
        "Each version of this site's documents you agreed to, when you agreed, "
        "the language you were shown it in, the translated wording and the "
        "notice you were shown, and the wording of the original."
    )
    description_with_address_and_language = _(
        "Each version of this site's documents you agreed to, when you agreed, "
        "the address you agreed from, the language you were shown it in, the "
        "translated wording and the notice you were shown, and the wording of "
        "the original."
    )

    @property
    def key(self) -> str:
        """The section's key, ``agreements``."""
        return AGREEMENTS

    def collect(self, user: AbstractBaseUser) -> PersonalDataSection:
        """Read the person's acceptances, each with the wording stored at publication.

        Args:
            user: The person whose acceptances are wanted.

        Returns:
            One row per acceptance: document, version, time and wording, the
            address agreed from when any acceptance holds one, and, when any
            acceptance was given on a translated page, the language shown
            (a ``Shown`` holding its code and name), the translated wording
            and summary live at that moment and the notice shown. These are
            ``None`` for an acceptance given on the original. The section is
            read by its key, so another kind of record joining the answer
            changes nothing here.
        """
        record = records.produce(Acceptance.subject_of(user))
        section = next(s for s in record.sections if s.key == records.ACCEPTANCES)
        with_address = any(entry.ip_address for entry in section.entries)
        with_language = any(entry.language for entry in section.entries)
        columns = [
            ("document", _("Document")),
            ("version", _("Version")),
            ("accepted_at", _("Agreed on")),
        ]
        if with_address:
            columns.append(("ip_address", _("Address you agreed from")))
        if with_language:
            columns += [
                ("language", _("Language you were shown")),
                ("translated_wording", _("The translated wording you were shown")),
                ("translated_summary", _("The translated summary you were shown")),
                ("translation_notice", _("The notice you were shown")),
            ]
        columns.append(("wording", _("The wording you agreed to")))
        descriptions = {
            (False, False): self.description,
            (True, False): self.description_with_address,
            (False, True): self.description_with_language,
            (True, True): self.description_with_address_and_language,
        }
        return PersonalDataSection(
            key=self.key,
            heading=self.heading,
            description=descriptions[with_address, with_language],
            columns=tuple(columns),
            rows=tuple(
                (
                    entry.document,
                    entry.version,
                    entry.accepted_at,
                    *((entry.ip_address,) if with_address else ()),
                    *(
                        (
                            Shown(entry.language, entry.language_name)
                            if entry.language
                            else None,
                            entry.translated_wording or None,
                            entry.translated_summary or None,
                            entry.notice or None,
                        )
                        if with_language
                        else ()
                    ),
                    entry.wording,
                )
                for entry in section.entries
            ),
        )


class DeclaredPersonalData:
    """What the project declares it holds about a person, read once per process.

    The kinds listed in ``MVP_COMPLIANCE_PERSONAL_DATA`` are imported the first
    time they are asked about and kept until the setting changes, so the
    account-area menu and the URLconf ask without importing anything again.
    Each read still hands out new instances. A kind that fails to import is
    not kept, and is logged rather than swallowed.
    """

    #: The declared kinds' classes, once imported.
    loaded: list[type] | None = None

    @classmethod
    def clear(cls, *, setting: str = "", **kwargs: Any) -> None:
        """Forget the kept classes when the declaration changes.

        Connected to ``setting_changed``, so ``override_settings`` is honoured.

        Args:
            setting: The name of the setting that changed.
            **kwargs: The rest of the signal's arguments.
        """
        if setting in ("", "MVP_COMPLIANCE_PERSONAL_DATA"):
            cls.loaded = None

    @staticmethod
    def declared() -> bool:
        """Say whether the project declares what it holds about a person.

        Returns:
            ``True`` while ``MVP_COMPLIANCE_PERSONAL_DATA`` is set, an empty
            list included, and ``False`` while it is absent. Nothing declared
            is imported.
        """
        return personal_data_paths() is not None

    @classmethod
    def kinds(cls) -> list[PersonalData] | None:
        """Return an instance of each declared kind.

        Returns:
            One instance of each kind in the order declared: ``None`` while the
            setting is absent and ``[]`` when it is empty.
        """
        paths = personal_data_paths()
        if paths is None:
            return None
        if cls.loaded is None:
            cls.loaded = [import_string(path) for path in paths]
        return [kind() for kind in cls.loaded]

    @staticmethod
    def path(kind: PersonalData) -> str:
        """Name a kind by its dotted path.

        Args:
            kind: A declared kind.

        Returns:
            The module and qualified name of its class.
        """
        return f"{type(kind).__module__}.{type(kind).__qualname__}"

    @classmethod
    def deletion_offered(cls) -> bool:
        """Say whether the project has declared how every kind it holds is deleted.

        Returns:
            ``True`` when ``MVP_COMPLIANCE_PERSONAL_DATA`` lists at least one
            kind and every kind says how it is erased. ``False`` otherwise,
            including when a kind cannot be imported, which is logged once for
            each distinct failure and which the system check reports.
        """
        try:
            kinds = cls.kinds()
            return bool(kinds) and all(
                isinstance(kind, PersonalData) and kind.says_how_erased
                for kind in kinds  # type: ignore[union-attr]
            )
        except Exception as failure:
            # The menu asks on every request, so a failure is logged once for
            # each distinct message, with its traceback, and not again.
            message = repr(failure)
            if message not in logged_failures:
                logged_failures.add(message)
                logger.exception(
                    "A kind declared in MVP_COMPLIANCE_PERSONAL_DATA cannot be "
                    "loaded, so the delete page is not offered"
                )
            return False


setting_changed.connect(DeclaredPersonalData.clear, weak=False)


def get_personal_data() -> list[PersonalData] | None:
    """Read the kinds the project declares; see ``DeclaredPersonalData.kinds``.

    Returns:
        An instance of each declared kind, ``None`` while the setting is absent.
    """
    return DeclaredPersonalData.kinds()


def kind_path(kind: PersonalData) -> str:
    """Name a kind by its dotted path; see ``DeclaredPersonalData.path``.

    Args:
        kind: A declared kind.

    Returns:
        The module and qualified name of its class.
    """
    return DeclaredPersonalData.path(kind)


def personal_data_declared() -> bool:
    """Say whether the project declares what it holds; see ``DeclaredPersonalData``.

    Returns:
        Whether ``MVP_COMPLIANCE_PERSONAL_DATA`` is set.
    """
    return DeclaredPersonalData.declared()


def deletion_offered() -> bool:
    """Say whether deletion is offered; see ``DeclaredPersonalData.deletion_offered``.

    Returns:
        Whether every declared kind says how it is erased.
    """
    return DeclaredPersonalData.deletion_offered()


class PersonalDataCopy:
    """A person's copy: a readable page, the same records as data, and their files.

    Args:
        user: The person the copy is for.
        sections: What each kind holds about them, in the order they appear.
        made_at: When the copy was made.
        site_name: What the readable page calls the site.
        theme: The theme the readable page is drawn in.

    Attributes:
        user: The person the copy is for.
        sections: What each kind holds about them, in the order they appear.
        made_at: When the copy was made.
        site_name: What the readable page calls the site.
        theme: The theme the readable page is drawn in.
    """

    user: AbstractBaseUser
    sections: list[PersonalDataSection]
    made_at: datetime
    site_name: str
    theme: str

    def __init__(
        self,
        user: AbstractBaseUser,
        sections: list[PersonalDataSection],
        made_at: datetime,
        site_name: str,
        theme: str,
    ) -> None:
        self.user = user
        self.sections = sections
        self.made_at = made_at
        self.site_name = site_name
        self.theme = theme

    @classmethod
    def make(
        cls,
        user: AbstractBaseUser,
        kinds: list[PersonalData],
        file: IO[bytes],
        site_name: str,
    ) -> tuple["PersonalDataCopy", str]:
        """Make ``user``'s copy now and write it to ``file``. Needs no request.

        The readable page calls the site by the title of django-mvp's sidebar,
        and by ``site_name`` when the project gives none. It is drawn in
        django-mvp's default theme.

        Args:
            user: The person the copy is for.
            kinds: The kinds the copy holds, in the order they appear.
            file: A seekable binary file to write the archive to.
            site_name: What the readable page calls the site when django-mvp
                names no title.

        Returns:
            The copy and the file name to hand it over as, which carries the
            day it was made on the site's clock.
        """
        made_at = timezone.now()
        copy = cls(
            user,
            cls.collect(user, kinds),
            made_at,
            MVP_CONFIG["layout"]["sidebar"].get("title") or site_name,
            MVP_CONFIG["theme"]["default"],
        )
        copy.write(file)
        made_on = site_local_time(made_at).date()
        return copy, f"copy-of-your-data-{made_on:%Y-%m-%d}.zip"

    @staticmethod
    def collect(
        user: AbstractBaseUser, kinds: list[PersonalData]
    ) -> list[PersonalDataSection]:
        """Read every kind's records about ``user``, before anything is written.

        A kind the person has no records of is left out, so the copy holds only
        what is held about them. A kind that cannot read its records fails as
        ``PersonalDataError``, naming that kind.

        Args:
            user: The person whose records are wanted.
            kinds: The kinds to read, in the order they are to appear.

        Returns:
            One section per kind holding at least one record, in the same order.
        """
        sections = []
        for kind in kinds:
            path = kind_path(kind)
            with PersonalDataCopy.guard(path):
                section = kind.collect(user)
                PersonalDataCopy.check(section)
            if section.rows:
                sections.append(replace(section, kind=path))
        return sections

    @staticmethod
    def check(section: Any) -> None:
        """Refuse a section no copy can be drawn from.

        Args:
            section: What a kind's ``collect()`` returned.

        Raises:
            TypeError: It is not a ``PersonalDataSection``.
            ValueError: A row does not have a value for each column.
        """
        if not isinstance(section, PersonalDataSection):
            raise TypeError(f"collect() returned {type(section).__name__}")
        for row in section.rows:
            if len(row) != len(section.columns):
                raise ValueError("a row is not as long as the columns")

    @staticmethod
    @contextmanager
    def guard(kind: str) -> Iterator[None]:
        """Name the kind that fails, whatever the failure.

        Args:
            kind: The dotted path of the kind being read, written or drawn.

        Raises:
            PersonalDataError: When the block raises, from the original error.
        """
        try:
            yield
        except PersonalDataError:
            raise
        except Exception as error:
            raise PersonalDataError(kind) from error

    def write(self, file: IO[bytes]) -> None:
        """Write the copy as a zip archive.

        Args:
            file: A seekable binary file to write the archive to.
        """
        with zipfile.ZipFile(file, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("index.html", self.get_page())
            archive.writestr("data.json", self.get_json())
            for section in self.sections:
                for row in section.rows:
                    for value in row:
                        if isinstance(value, CopiedFile):
                            with (
                                self.guard(section.kind),
                                value.field_file.open("rb") as source,
                                archive.open(
                                    value.path, "w", force_zip64=True
                                ) as target,
                            ):
                                shutil.copyfileobj(source, target)

    def get_json(self) -> str:
        """Return ``data.json``, each section encoded under its kind's guard.

        A value a kind hands back that JSON cannot hold fails as that kind, with
        ``PersonalDataError``.

        Returns:
            The JSON text.

        Raises:
            Exception: The encoding failed and no single kind's section is the
                cause; the original error is raised again.
        """
        data = self.get_data()
        try:
            return json.dumps(data, cls=DjangoJSONEncoder, indent=2, ensure_ascii=False)
        except Exception:
            for section, encoded in zip(self.sections, data["sections"], strict=True):
                with self.guard(section.kind):
                    json.dumps(encoded, cls=DjangoJSONEncoder)
            raise

    def get_data(self) -> dict[str, Any]:
        """Return the copy as data: each kind it holds, each record keyed by field name.

        Returns:
            The structure written to ``data.json``. A file is its path in the copy.
        """
        return {
            "made_at": self.made_at,
            "person": self.user.get_username(),
            "sections": [self.get_encodable(section) for section in self.sections],
        }

    def get_encodable(self, section: PersonalDataSection) -> dict[str, Any]:
        """Describe one section as data, failing as its kind when it cannot.

        Args:
            section: What one kind holds.

        Returns:
            The section's entry in ``data.json``.
        """
        with self.guard(section.kind):
            return {
                "key": section.key,
                "heading": str(section.heading),
                "fields": {name: str(label) for name, label in section.columns},
                "records": [
                    {
                        column[0]: self.get_stored(value)
                        for column, value in zip(section.columns, row, strict=True)
                    }
                    for row in section.rows
                ],
            }

    def get_page(self) -> str:
        """Draw the readable page, with the site's stylesheet inline.

        Returns:
            The page's HTML.

        Raises:
            ImproperlyConfigured: django-mvp's stylesheet cannot be found.
        """
        path = finders.find("css/django-mvp.css")
        if not isinstance(path, str):
            raise ImproperlyConfigured("django-mvp's stylesheet cannot be found.")
        with open(path, encoding="utf-8") as stylesheet:
            css = stylesheet.read()
        return render_to_string(
            "mvp_compliance/copy/index.html",
            {
                "css": css,
                "theme": self.theme,
                "site_name": self.site_name,
                "made_at": self.made_at,
                "person": self.user.get_username(),
                "sections": [
                    self.get_guarded_section(section) for section in self.sections
                ],
            },
        )

    def get_guarded_section(self, section: PersonalDataSection) -> dict[str, Any]:
        """Describe one section for the readable page, failing as its kind.

        Args:
            section: What one kind holds.

        Returns:
            The result of ``get_section``.
        """
        with self.guard(section.kind):
            return self.get_section(section)

    def get_section(self, section: PersonalDataSection) -> dict[str, Any]:
        """Describe one section for the readable page.

        Args:
            section: What one kind holds.

        Returns:
            What the page's template draws: the section's labels, its rows as
            ``(name, label, value)`` and, for a kind with its own template, that
            template's output.
        """
        rows = [
            [
                (name, label, self.get_value(value))
                for (name, label), value in zip(section.columns, row, strict=True)
            ]
            for row in section.rows
        ]
        acceptances = section.key == AGREEMENTS
        names = [name for name, _label in section.columns]
        rendered = ""
        if section.template_name and not acceptances:
            with self.guard(section.kind):
                rendered = render_to_string(
                    section.template_name, {"section": section, "user": self.user}
                )
        return {
            "slug": section.key,
            "heading": section.heading,
            "description": section.description,
            "single": section.single,
            "labels": [label for _name, label in section.columns],
            "rows": rows,
            "records": (
                [dict(zip(names, row, strict=True)) for row in section.rows]
                if acceptances
                else rows
            ),
            "rendered": rendered,
            "acceptances": acceptances,
        }

    @staticmethod
    def get_stored(value: Any) -> Any:
        """Return a value as ``data.json`` holds it.

        Args:
            value: One value of a record.

        Returns:
            A file's path in the copy, the stored side of a ``Shown``, or the
            value itself.
        """
        if isinstance(value, CopiedFile):
            return value.path
        if isinstance(value, Shown):
            return value.value
        return value

    @staticmethod
    def get_value(value: Any) -> dict[str, Any]:
        """Return a value as a person reads it, with its path when it is a file.

        Args:
            value: One value of a record.

        Returns:
            The ``text`` to show, ``None`` when there is no value, and the
            ``path`` of a file inside the copy.
        """
        if isinstance(value, CopiedFile):
            return {"text": value.name, "path": value.path}
        if isinstance(value, Shown):
            value = value.text
        if value is None or value == "":
            return {"text": None}
        if isinstance(value, datetime):
            # A naive value is shown as it is: it belongs to a site with USE_TZ off.
            local = site_local_time(value)
            return {"text": date_format(local, "DATETIME_FORMAT")}
        if isinstance(value, date):
            return {"text": date_format(value)}
        return {"text": value}
