"""Tests for mvp_compliance.reading."""

import pytest
from django.test import override_settings
from django.utils import translation

from mvp_compliance.reading import ReaderLanguage
from tests.factories import TranslationFactory, VersionFactory


@pytest.mark.usefixtures("site_languages")
class TestReaderLanguageCandidates:
    """The translations a reader is offered, best first."""

    @pytest.mark.parametrize(
        ("code", "expected"),
        [
            ("de", ("de",)),
            ("de-at", ("de",)),
            ("fr", ("fr",)),
            ("en", ()),
            ("en-gb", ()),
            ("it", ()),
        ],
    )
    def test_a_code_is_narrowed_to_the_offered_languages(self, code, expected):
        assert ReaderLanguage(code).candidates == expected

    def test_an_offered_regional_code_comes_before_its_general_language(self):
        with override_settings(
            LANGUAGES=[("en", "English"), ("de", "German"), ("de-at", "Austrian")]
        ):
            assert ReaderLanguage("de-at").candidates == ("de-at", "de")

    def test_the_main_language_is_never_a_candidate(self):
        with override_settings(
            LANGUAGES=[("en", "English"), ("en-gb", "British"), ("de", "German")]
        ):
            assert ReaderLanguage("en-gb").candidates == ("en-gb",)
            assert ReaderLanguage("en-us").candidates == ()


class TestReaderLanguageOnASingleLanguageSite:
    """A site that sets no LANGUAGES offers no translation."""

    def test_no_language_is_a_candidate(self):
        assert ReaderLanguage("de").candidates == ()


@pytest.mark.usefixtures("site_languages")
class TestReaderLanguageActive:
    """The language the request is being served in."""

    def test_it_is_the_active_language(self):
        with translation.override("de-at"):
            assert ReaderLanguage.active() == ReaderLanguage("de-at")

    def test_it_is_the_main_language_while_translation_is_off(self):
        with translation.override(None):
            assert ReaderLanguage.active() == ReaderLanguage("en")


@pytest.mark.usefixtures("site_languages")
class TestReaderLanguageSubmitted:
    """The language a submitted page says it was drawn in."""

    @pytest.mark.parametrize("code", ["de", "fr", "en"])
    def test_an_offered_code_or_the_main_language_is_a_reader_language(self, code):
        assert ReaderLanguage.submitted(code) == ReaderLanguage(code)

    def test_no_code_is_the_main_language(self):
        assert ReaderLanguage.submitted("") == ReaderLanguage("en")

    @pytest.mark.parametrize("code", ["it", "de-at", "xx"])
    def test_a_code_that_is_neither_the_main_language_nor_offered_is_none(self, code):
        assert ReaderLanguage.submitted(code) is None

    def test_a_site_that_offers_no_other_language_offers_no_code(self):
        with override_settings(LANGUAGES=[("en", "English")]):
            assert ReaderLanguage.submitted("de") is None


@pytest.mark.django_db
@pytest.mark.usefixtures("site_languages")
class TestReaderLanguagePick:
    """The best of the translations of one version."""

    def test_the_exact_code_is_picked_over_the_general_language(self):
        version = VersionFactory(pending=True)
        with override_settings(
            LANGUAGES=[("en", "English"), ("de", "German"), ("de-at", "Austrian")]
        ):
            general = TranslationFactory(version=version, language="de", live=True)
            exact = TranslationFactory(version=version, language="de-at", live=True)

            picked = ReaderLanguage("de-at").pick([general, exact])

        assert picked == exact

    def test_the_general_language_is_picked_when_the_exact_code_has_none(self):
        general = TranslationFactory(language="de", live=True)

        assert ReaderLanguage("de-at").pick([general]) == general

    def test_it_is_none_when_no_translation_is_in_a_candidate_language(self):
        french = TranslationFactory(language="fr", live=True)

        assert ReaderLanguage("de").pick([french]) is None
        assert ReaderLanguage("de").pick([]) is None
