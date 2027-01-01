"""System checks for the package's settings, the agreement check and personal data."""

import math
from collections.abc import Mapping, Sequence
from typing import Any

from django.apps import AppConfig, apps
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.middleware import AuthenticationMiddleware
from django.core.checks import CheckMessage, Error
from django.core.checks import Warning as CheckWarning
from django.core.exceptions import FieldDoesNotExist, ValidationError
from django.core.validators import validate_slug
from django.db import models
from django.shortcuts import resolve_url
from django.urls import NoReverseMatch, reverse
from django.utils.module_loading import import_string
from django.utils.translation import gettext as _

from mvp_compliance.conf import (
    agreement_check_interval,
    agreement_exempt_urls,
    agreement_exempt_users,
    agreement_redirect_url,
    declared_documents,
    personal_data_paths,
)
from mvp_compliance.personal_data import AGREEMENTS, PersonalData

AGREEMENT_MIDDLEWARE = "mvp_compliance.middleware.AgreementMiddleware"
ACCOUNT_MIDDLEWARE = "allauth.account.middleware.AccountMiddleware"

SETTING = "MVP_COMPLIANCE_PERSONAL_DATA"

#: The settings that are lists of strings, which a bare string would be read
#: from a character at a time, and where each is read.
LIST_SETTINGS = {
    "MVP_COMPLIANCE_AGREEMENT_EXEMPT_URLS": agreement_exempt_urls,
    "MVP_COMPLIANCE_AGREEMENT_EXEMPT_USERS": agreement_exempt_users,
}


def check_settings(
    app_configs: Sequence[AppConfig] | None, **kwargs: Any
) -> list[CheckMessage]:
    """Report a setting of the package that cannot work, whatever else is set.

    Registered from ``MvpComplianceConfig.ready()``.

    Args:
        app_configs: The app configs being checked. Not used.
        **kwargs: The remaining arguments Django passes to every check.

    Returns:
        ``mvp_compliance.E010`` when ``MVP_COMPLIANCE_DOCUMENTS`` is not a
        mapping, and ``mvp_compliance.E011`` when
        ``MVP_COMPLIANCE_AGREEMENT_REDIRECT_URL`` is a name that does not
        reverse.
    """
    errors: list[CheckMessage] = []
    if not isinstance(declared_documents(), Mapping):
        errors.append(
            Error(
                _("%(setting)s is not a mapping.")
                % {"setting": "MVP_COMPLIANCE_DOCUMENTS"},
                hint=_("Map each slug to a name: %(example)s.")
                % {
                    "example": "MVP_COMPLIANCE_DOCUMENTS = "
                    '{"privacy-policy": "Privacy"}'
                },
                id="mvp_compliance.E010",
            )
        )
    try:
        resolve_url(agreement_redirect_url())
    except NoReverseMatch:
        errors.append(
            Error(
                _("%(setting)s names an address that does not exist.")
                % {"setting": "MVP_COMPLIANCE_AGREEMENT_REDIRECT_URL"},
                hint=_("Give a path, a full address or the name of a URL pattern."),
                id="mvp_compliance.E011",
            )
        )
    return errors


def check_agreement_middleware(
    app_configs: Sequence[AppConfig] | None, **kwargs: Any
) -> list[CheckMessage]:
    """Report a listed agreement check that would redirect nobody, or everybody.

    Registered from ``MvpComplianceConfig.ready()``. Nothing is reported while
    the project has not listed ``AgreementMiddleware`` in ``MIDDLEWARE``.

    Args:
        app_configs: The app configs being checked. Not used.
        **kwargs: The remaining arguments Django passes to every check.

    Returns:
        ``mvp_compliance.E001`` when the page that asks has no address, and
        ``mvp_compliance.E002`` when nothing that identifies the signed-in user
        comes before the middleware, ``mvp_compliance.E003`` for each
        setting that is a list and has been given as anything but a list or
        tuple, ``mvp_compliance.E004`` when the interval between checks is not
        a finite number of seconds that is not negative,
        ``mvp_compliance.W001`` for an exempt address of ``/``, which covers
        every address, and ``mvp_compliance.W002`` for one with no leading
        slash, which covers none.
    """
    middleware = list(settings.MIDDLEWARE)
    if AGREEMENT_MIDDLEWARE not in middleware:
        return []
    errors: list[CheckMessage] = []
    try:
        reverse("mvp_compliance:agree")
    except NoReverseMatch:
        errors.append(
            Error(
                _("The page that asks a person to agree has no address."),
                hint=_("Add %(line)s to the project's URLconf.")
                % {"line": 'path("legal/", include("mvp_compliance.urls"))'},
                id="mvp_compliance.E001",
            )
        )
    if not any(
        identifies_the_user(name)
        for name in middleware[: middleware.index(AGREEMENT_MIDDLEWARE)]
    ):
        errors.append(
            Error(
                _("Nothing that identifies the signed-in user comes before the check."),
                hint=_("List %(check)s after %(authentication)s in MIDDLEWARE.")
                % {
                    "check": AGREEMENT_MIDDLEWARE,
                    "authentication": "django.contrib.auth.middleware."
                    "AuthenticationMiddleware",
                },
                id="mvp_compliance.E002",
            )
        )
    for name, read in LIST_SETTINGS.items():
        if not isinstance(read(), list | tuple):
            errors.append(
                Error(
                    _("%(setting)s is not a list.") % {"setting": name},
                    hint=_("Write it as a list, even for one entry: %(example)s.")
                    % {"example": f'{name} = ["..."]'},
                    id="mvp_compliance.E003",
                )
            )
    interval = agreement_check_interval()
    if (
        isinstance(interval, bool)
        or not isinstance(interval, int | float)
        or not math.isfinite(interval)
        or interval < 0
    ):
        errors.append(
            Error(
                _("%(setting)s is not a finite number of seconds, or is negative.")
                % {"setting": "MVP_COMPLIANCE_AGREEMENT_CHECK_INTERVAL"},
                hint=_("Give it as a number of seconds, such as %(example)s.")
                % {"example": "60"},
                id="mvp_compliance.E004",
            )
        )
    errors.extend(check_exempt_urls())
    return errors


def check_exempt_urls() -> list[CheckMessage]:
    """Report an exempt address that covers every address or none.

    Returns:
        ``mvp_compliance.W001`` for an entry of ``/``, and
        ``mvp_compliance.W002`` for a string entry with no leading slash.
        Nothing while the setting is not a list or tuple: ``E003`` reports that.
    """
    entries = agreement_exempt_urls()
    if not isinstance(entries, list | tuple):
        return []
    messages: list[CheckMessage] = []
    name = "MVP_COMPLIANCE_AGREEMENT_EXEMPT_URLS"
    for entry in entries:
        if entry == "/":
            messages.append(
                CheckWarning(
                    _("%(setting)s holds %(entry)s, which covers every address.")
                    % {"setting": name, "entry": '"/"'},
                    hint=_("The agreement check does nothing while it is listed."),
                    id="mvp_compliance.W001",
                )
            )
        elif isinstance(entry, str) and entry and not entry.startswith("/"):
            messages.append(
                CheckWarning(
                    _("%(setting)s holds %(entry)s, which does not start with a slash.")
                    % {"setting": name, "entry": f'"{entry}"'},
                    hint=_(
                        "An address is compared with the request's path, "
                        "so it matches nothing."
                    ),
                    id="mvp_compliance.W002",
                )
            )
    return messages


def check_personal_data(
    app_configs: Sequence[AppConfig] | None, **kwargs: Any
) -> list[CheckMessage]:
    """Report a declaration of personal data that cannot be read or confirmed.

    Registered from ``MvpComplianceConfig.ready()``. Nothing is reported while
    the project has not set ``MVP_COMPLIANCE_PERSONAL_DATA``.

    Args:
        app_configs: The app configs being checked. Not used.
        **kwargs: The remaining arguments Django passes to every check.

    Returns:
        ``mvp_compliance.E005`` when the setting is a string or not a list,
        ``mvp_compliance.E006`` for each path that does not name a
        ``PersonalData`` subclass that can be imported and created, and for
        each kind whose key an earlier kind already has,
        ``mvp_compliance.E007`` for each field a kind lists that its model
        lacks or that is not a column of the model's own table,
        ``mvp_compliance.E008`` for each part of django-allauth's account app
        the pages need and the project lacks,
        ``mvp_compliance.E009`` for each kind that does not say how it is
        erased once another does, for each ``erasure`` that is neither
        constant, and for ``DELETE`` on a kind that does not say whose rows
        are whose, ``mvp_compliance.E012`` when allauth's addresses are not
        mounted, ``mvp_compliance.E013`` for each kind that reads its rows
        without saying whose they are, ``mvp_compliance.E014`` for each key
        that is not a slug, and ``mvp_compliance.W003`` for each kind deleted
        with the account whose model has no cascading foreign key to it.
    """
    paths = personal_data_paths()
    if paths is None:
        return []
    if not isinstance(paths, list | tuple):
        return [
            Error(
                _("%(setting)s is not a list.") % {"setting": SETTING},
                hint=_(
                    "Write it as a list of dotted paths, even for one kind: %(example)s."
                )
                % {"example": f'{SETTING} = ["accounts.personal_data.Profile"]'},
                id="mvp_compliance.E005",
            )
        ]
    errors: list[CheckMessage] = []
    imported: list[tuple[str, PersonalData]] = []
    # The package's own section is always in a copy, so its key is taken.
    kinds: dict[str, str] = {
        AGREEMENTS: "mvp_compliance.personal_data.AgreementsPersonalData"
    }
    for path in paths:
        kind = import_kind(path)
        if kind is None:
            errors.append(
                Error(
                    _("%(path)s does not name a PersonalData subclass.")
                    % {"path": path},
                    hint=_("Name a class that subclasses %(base)s.")
                    % {"base": "mvp_compliance.personal_data.PersonalData"},
                    id="mvp_compliance.E006",
                )
            )
            continue
        try:
            instance = kind()
            key = instance.key
        except Exception as failure:
            errors.append(
                Error(
                    _("%(path)s cannot be created: %(failure)s.")
                    % {"path": path, "failure": repr(failure)},
                    hint=_("A kind is created with no arguments."),
                    id="mvp_compliance.E006",
                )
            )
            continue
        imported.append((path, instance))
        errors.extend(check_kind(path, instance))
        if key in kinds:
            errors.append(
                Error(
                    _("%(first)s and %(second)s have the same key, %(key)s.")
                    % {"first": kinds[key], "second": path, "key": key},
                    hint=_("Set a different key on one of them."),
                    id="mvp_compliance.E006",
                )
            )
        kinds.setdefault(key, path)
        errors.extend(check_fields(path, kind))
    return errors + check_erasure(imported) + check_account_app()


def check_kind(path: str, kind: PersonalData) -> list[CheckMessage]:
    """Report a kind that cannot be read from or named in a copy.

    Args:
        path: The dotted path the kind was declared by.
        kind: An instance of it.

    Returns:
        ``mvp_compliance.E013`` when it neither overrides ``collect`` nor
        ``get_queryset``, and ``mvp_compliance.E014`` when its key is not a
        slug, since it becomes a folder name and an HTML id.
    """
    errors: list[CheckMessage] = []
    own = type(kind)
    if own.collect is PersonalData.collect and (
        own.get_queryset is PersonalData.get_queryset
    ):
        errors.append(
            Error(
                _("%(path)s does not say whose rows are whose.") % {"path": path},
                hint=_(
                    "Override get_queryset(), or collect() for data that is not rows."
                ),
                id="mvp_compliance.E013",
            )
        )
    try:
        validate_slug(kind.key)
    except ValidationError:
        errors.append(
            Error(
                _("The key of %(path)s, %(key)s, is not a slug.")
                % {"path": path, "key": kind.key},
                hint=_("Use letters, digits, hyphens and underscores only."),
                id="mvp_compliance.E014",
            )
        )
    return errors


def check_fields(path: str, kind: type[PersonalData]) -> list[CheckMessage]:
    """Report a field a kind lists that its model lacks or cannot hold in a copy.

    Args:
        path: The dotted path the kind was declared by.
        kind: The kind's class.

    Returns:
        ``mvp_compliance.E007`` for each name in ``fields`` that is not a field
        of the model, and for each that is not a column of the model's own
        table: a many-to-many, a reverse or a generic relation has no single
        value to write.
    """
    model = kind.model
    if model is None:
        return []
    errors: list[CheckMessage] = []
    for name in kind.fields:
        try:
            field = model._meta.get_field(name)
        except FieldDoesNotExist:
            errors.append(
                Error(
                    _("%(path)s lists %(field)s, which %(model)s does not have.")
                    % {"path": path, "field": name, "model": model.__name__},
                    hint=_("Remove it from fields, or correct its spelling."),
                    id="mvp_compliance.E007",
                )
            )
            continue
        if not field.concrete or field.many_to_many or field.one_to_many:
            errors.append(
                Error(
                    _("%(path)s lists %(field)s, which is not stored on %(model)s.")
                    % {"path": path, "field": name, "model": model.__name__},
                    hint=_(
                        "Only a field with a column of its own can be copied. "
                        "Read other rows in collect()."
                    ),
                    id="mvp_compliance.E007",
                )
            )
    return errors


def check_erasure(kinds: list[tuple[str, PersonalData]]) -> list[CheckMessage]:
    """Report a declaration that says how some kinds are erased and not others.

    Args:
        kinds: Each declared kind with the path it was declared by.

    Returns:
        ``mvp_compliance.E009`` for each kind that does not say how it is
        erased while another does, for each ``erasure`` that is neither
        ``PersonalData.DELETE`` nor ``PersonalData.WITH_ACCOUNT``, and for
        ``DELETE`` on a kind that does not override ``get_queryset``, which
        has no rows to delete. ``mvp_compliance.W003`` for a kind erased
        ``WITH_ACCOUNT`` whose model has no foreign key to the account that
        deletes with it. Nothing while no kind says anything.
    """
    if not any(kind.says_how_erased for _path, kind in kinds):
        return []
    constants = (PersonalData.DELETE, PersonalData.WITH_ACCOUNT)
    errors: list[CheckMessage] = []
    for path, kind in kinds:
        if kind.erasure is not None and kind.erasure not in constants:
            message = _("%(path)s sets erasure to something other than %(constants)s.")
        elif not kind.says_how_erased:
            message = _("%(path)s does not say how its records are deleted.")
        elif (
            kind.erasure == PersonalData.DELETE
            and type(kind).erase is PersonalData.erase
            and type(kind).get_queryset is PersonalData.get_queryset
        ):
            message = _(
                "%(path)s deletes the rows get_queryset() returns, and has none."
            )
        else:
            errors.extend(check_deleted_with_the_account(path, kind))
            continue
        errors.append(
            Error(
                message
                % {"path": path, "constants": "PersonalData.DELETE or WITH_ACCOUNT"},
                hint=_(
                    "Set erasure to PersonalData.DELETE or PersonalData.WITH_ACCOUNT, "
                    "or override erase()."
                ),
                id="mvp_compliance.E009",
            )
        )
    return errors


def check_deleted_with_the_account(path: str, kind: PersonalData) -> list[CheckMessage]:
    """Report a kind said to go with the account whose rows would outlive it.

    Args:
        path: The dotted path the kind was declared by.
        kind: An instance of it.

    Returns:
        ``mvp_compliance.W003`` when the kind is erased ``WITH_ACCOUNT`` and its
        model has no foreign key to the user model that cascades. The delete
        page tells the person such records are deleted.
    """
    model = kind.model
    if kind.erasure != PersonalData.WITH_ACCOUNT or model is None:
        return []
    if cascades_from(model, get_user_model(), set()):
        return []
    return [
        CheckWarning(
            _("%(path)s is deleted with the account, but %(model)s does not cascade.")
            % {"path": path, "model": model.__name__},
            hint=_(
                "Its rows would stay after the account goes, though the delete "
                "page lists them as deleted. Delete them in erase() instead."
            ),
            id="mvp_compliance.W003",
        )
    ]


def cascades_from(model: type[models.Model], user_model: type, seen: set) -> bool:
    """Say whether deleting a ``user_model`` row deletes the rows of ``model``.

    Args:
        model: The model of a kind.
        user_model: The project's user model.
        seen: The models already visited.

    Returns:
        Whether ``model`` is the user model, or has a foreign key that cascades
        to the user model or to a model that cascades from it.
    """
    if issubclass(model, user_model):
        return True
    seen.add(model)
    return any(
        field.concrete
        and (field.many_to_one or field.one_to_one)
        and getattr(field.remote_field, "on_delete", None) is models.CASCADE
        and field.related_model not in seen
        and cascades_from(
            field.related_model,  # type: ignore[arg-type]
            user_model,
            seen,
        )
        for field in model._meta.get_fields()
    )


def check_account_app() -> list[CheckMessage]:
    """Report what django-allauth's account app lacks for confirming a person.

    Returns:
        ``mvp_compliance.E008`` when ``allauth.account`` is not installed, and
        again when its middleware is not listed, and ``mvp_compliance.E012``
        when its addresses are not mounted.
    """
    errors: list[CheckMessage] = []
    if not apps.is_installed("allauth.account"):
        errors.append(
            Error(
                _("The pages that copy or delete a person's data need allauth."),
                hint=_("Install the extra %(extra)s and add %(app)s to INSTALLED_APPS.")
                % {
                    "extra": "django-mvp-compliance[personal-data]",
                    "app": "allauth.account",
                },
                id="mvp_compliance.E008",
            )
        )
    if ACCOUNT_MIDDLEWARE not in settings.MIDDLEWARE:
        errors.append(
            Error(
                _("The pages that copy or delete data need allauth's middleware."),
                hint=_("Add %(middleware)s to MIDDLEWARE.")
                % {"middleware": ACCOUNT_MIDDLEWARE},
                id="mvp_compliance.E008",
            )
        )
    if apps.is_installed("allauth.account"):
        try:
            reverse("account_reauthenticate")
        except NoReverseMatch:
            errors.append(
                Error(
                    _(
                        "allauth's addresses are not mounted, "
                        "so nobody can confirm who they are."
                    ),
                    hint=_("Add %(line)s to the project's URLconf.")
                    % {"line": 'path("accounts/", include("allauth.urls"))'},
                    id="mvp_compliance.E012",
                )
            )
    return errors


def import_kind(path: object) -> type[PersonalData] | None:
    """Import the kind a path in the setting names.

    Args:
        path: An entry of ``MVP_COMPLIANCE_PERSONAL_DATA``.

    Returns:
        The class, or ``None`` when the entry is not a string, cannot be
        imported or is not a ``PersonalData`` subclass.
    """
    if not isinstance(path, str):
        return None
    try:
        kind = import_string(path)
    except Exception:  # a module that fails to import fails in any way
        return None
    if isinstance(kind, type) and issubclass(kind, PersonalData):
        return kind
    return None


def identifies_the_user(name: str) -> bool:
    """Say whether the middleware listed as ``name`` is Django's or a subclass of it.

    Args:
        name: A dotted path from ``MIDDLEWARE``.

    Returns:
        Whether it is ``AuthenticationMiddleware`` or a subclass of it. A path
        that cannot be imported, or names a function, is not.
    """
    try:
        middleware = import_string(name)
    except ImportError:
        return False
    return isinstance(middleware, type) and issubclass(
        middleware, AuthenticationMiddleware
    )
