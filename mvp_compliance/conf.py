"""The package's settings, each read through one function with its default.

Every function reads the setting when it is called, not when the module is
imported, so ``override_settings`` and a project that changes a setting at
run time are both followed. A value is returned as the project wrote it: the
system checks report what cannot work, so nothing here repairs a value.
"""

from datetime import datetime
from typing import Any

from django.conf import settings
from django.utils import timezone

#: Seconds a person found clear stays clear before they are looked at again.
DEFAULT_CHECK_INTERVAL = 60


def agreement_check_interval() -> Any:
    """Return ``MVP_COMPLIANCE_AGREEMENT_CHECK_INTERVAL``, ``60`` by default.

    Returns:
        ``MVP_COMPLIANCE_AGREEMENT_CHECK_INTERVAL``, ``60`` by default.
    """
    return getattr(
        settings, "MVP_COMPLIANCE_AGREEMENT_CHECK_INTERVAL", DEFAULT_CHECK_INTERVAL
    )


def agreement_exempt_users() -> Any:
    """Return ``MVP_COMPLIANCE_AGREEMENT_EXEMPT_USERS``, empty by default.

    Returns:
        ``MVP_COMPLIANCE_AGREEMENT_EXEMPT_USERS``, empty by default.
    """
    return getattr(settings, "MVP_COMPLIANCE_AGREEMENT_EXEMPT_USERS", ())


def agreement_exempt_urls() -> Any:
    """Return ``MVP_COMPLIANCE_AGREEMENT_EXEMPT_URLS``, empty by default.

    Returns:
        ``MVP_COMPLIANCE_AGREEMENT_EXEMPT_URLS``, empty by default.
    """
    return getattr(settings, "MVP_COMPLIANCE_AGREEMENT_EXEMPT_URLS", ())


def agreement_redirect_url() -> Any:
    """Return ``MVP_COMPLIANCE_AGREEMENT_REDIRECT_URL``, ``/`` by default.

    Returns:
        ``MVP_COMPLIANCE_AGREEMENT_REDIRECT_URL``, ``/`` by default.
    """
    return getattr(settings, "MVP_COMPLIANCE_AGREEMENT_REDIRECT_URL", "/")


def personal_data_paths() -> Any:
    """Return ``MVP_COMPLIANCE_PERSONAL_DATA``, ``None`` while it is absent.

    Returns:
        ``MVP_COMPLIANCE_PERSONAL_DATA``, ``None`` while it is absent.
    """
    return getattr(settings, "MVP_COMPLIANCE_PERSONAL_DATA", None)


def renderer_path() -> Any:
    """Return ``MVP_COMPLIANCE_RENDERER``, ``None`` while it is absent.

    Returns:
        ``MVP_COMPLIANCE_RENDERER``, ``None`` while it is absent.
    """
    return getattr(settings, "MVP_COMPLIANCE_RENDERER", None)


def acceptances_survive_account_removal() -> bool:
    """Say whether acceptances survive the removal of the account they name.

    Read at the point of use, not cached, so a change to the setting takes
    effect on the next account removal
    (docs/adr/0008-an-acceptance-outlives-the-account-it-names.md).

    Returns:
        ``MVP_COMPLIANCE_ACCEPTANCES_SURVIVE_ACCOUNT_REMOVAL``, ``True`` by default.
    """
    return bool(
        getattr(settings, "MVP_COMPLIANCE_ACCEPTANCES_SURVIVE_ACCOUNT_REMOVAL", True)
    )


def declared_documents() -> Any:
    """Return the documents the host project declares, by slug and name.

    Read at the point of use, not cached, so a change to the setting takes
    effect on the next migrate.

    Returns:
        ``MVP_COMPLIANCE_DOCUMENTS``, empty by default.
    """
    return getattr(settings, "MVP_COMPLIANCE_DOCUMENTS", {})


def record_ip_address() -> bool:
    """Say whether an acceptance keeps the address it was made from.

    Returns:
        ``MVP_COMPLIANCE_RECORD_IP_ADDRESS``, ``False`` by default.
    """
    return bool(getattr(settings, "MVP_COMPLIANCE_RECORD_IP_ADDRESS", False))


def site_local_time(value: datetime) -> datetime:
    """Return ``value`` in the zone the project's ``USE_TZ`` and active zone say.

    Args:
        value: A moment a record holds.

    Returns:
        The moment in the active time zone when the site uses time zones, and
        as it is when the site stores naive datetimes, which cannot be converted.
    """
    local = timezone.template_localtime(value)  # type: ignore[attr-defined]
    return local  # type: ignore[no-any-return]
