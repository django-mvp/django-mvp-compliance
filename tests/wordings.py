"""Helpers for tests that need a translation live at a chosen moment."""

from mvp_compliance.models import Translation
from tests.factories import AcceptanceFactory, TranslationFactory, UserFactory

NOTICE = "Dies ist eine Übersetzung. Das Original gilt."


def put_live_at(version, moment, language="de", **fields):
    """Put a wording of ``version`` live in ``language`` as of ``moment``.

    The site must offer the language: ask for the ``site_languages`` fixture.
    """
    translation = TranslationFactory(version=version, language=language, **fields)
    translation.publish()
    Translation._base_manager.filter(pk=translation.pk).update(published_at=moment)
    translation.refresh_from_db()
    return translation


def agreed_in_german(version, moment, user=None):
    """Record an acceptance given at ``moment`` on a page shown in German."""
    return AcceptanceFactory(
        user=user or UserFactory(),
        version=version,
        accepted_at=moment,
        language="de",
        translation_notice=NOTICE,
    )
