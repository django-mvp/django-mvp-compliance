"""Tests for mvp_compliance.reading."""

import pytest
from django.template.loader import render_to_string
from django.test import override_settings
from django.utils import translation

from mvp_compliance.models import SiteLanguages
from mvp_compliance.reading import ReaderLanguage, TranslationNotice
from tests.factories import TranslationFactory, VersionFactory


def live_translation(language="de", **kwargs):
    """Put a wording live on a version that is then published."""
    translation = TranslationFactory(language=language, live=True, **kwargs)
    if not translation.version.is_published:
        translation.version.publish()
    return translation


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


@pytest.mark.usefixtures("site_languages")
class TestReaderLanguageServed:
    """The code a page drawn for a reader hands back when it is submitted."""

    @pytest.mark.parametrize(
        ("code", "expected"),
        [("de", "de"), ("de-at", "de"), ("en", ""), ("it", "")],
    )
    def test_it_is_the_first_candidate_or_empty(self, code, expected):
        assert ReaderLanguage(code).served == expected

    def test_an_offered_regional_code_is_served_as_itself(self):
        with override_settings(
            LANGUAGES=[("en", "English"), ("de", "German"), ("de-at", "Austrian")]
        ):
            assert ReaderLanguage("de-at").served == "de-at"

    def test_it_is_empty_on_a_single_language_site(self):
        with override_settings(LANGUAGES=[("en", "English")]):
            assert ReaderLanguage("de").served == ""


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


@pytest.mark.django_db
@pytest.mark.usefixtures("site_languages")
class TestReaderLanguageLookup:
    """The wordings that serve a reader, for several versions at once."""

    def test_several_versions_are_read_in_one_query(self, django_assert_num_queries):
        first = live_translation()
        second = live_translation()
        reader = ReaderLanguage("de")

        with django_assert_num_queries(1):
            found = reader.lookup([first.version, second.version])

        assert found == {first.version.pk: first, second.version.pk: second}

    def test_a_reader_with_no_candidate_is_served_nothing_and_asks_nothing(
        self, django_assert_num_queries
    ):
        translation = live_translation()

        with django_assert_num_queries(0):
            found = ReaderLanguage("en").lookup([translation.version])

        assert found == {}

    def test_each_version_is_served_its_best_wording(self):
        with override_settings(
            LANGUAGES=[("en", "English"), ("de", "German"), ("de-at", "Austrian")]
        ):
            both = VersionFactory(pending=True)
            general = live_translation(version=both)
            exact = live_translation("de-at", version=both)
            only_general = live_translation()

            found = ReaderLanguage("de-at").lookup([both, only_general.version])

        assert found == {both.pk: exact, only_general.version.pk: only_general}
        assert general not in found.values()

    def test_a_version_with_no_wording_in_a_candidate_language_is_left_out(self):
        french = live_translation("fr")

        assert ReaderLanguage("de").lookup([french.version]) == {}


@pytest.mark.usefixtures("site_languages")
class TestTranslationNotice:
    """The words that say a text is a translation."""

    @pytest.mark.parametrize("build", ["for_document", "for_agreement"])
    def test_it_is_built_in_the_language_of_the_reader(self, build):
        german = getattr(TranslationNotice, build)(ReaderLanguage("de"))
        english = getattr(TranslationNotice, build)(ReaderLanguage("en"))

        assert german.text != english.text
        assert german.link_label != english.link_label

    @pytest.mark.parametrize("build", ["for_document", "for_agreement"])
    def test_it_names_the_language_of_the_original(self, build):
        notice = getattr(TranslationNotice, build)(ReaderLanguage("de"))

        assert notice.original_language == SiteLanguages.name(SiteLanguages.main())
        assert notice.original_language in notice.text

    def test_the_text_is_kept_as_written_when_the_active_language_changes(self):
        notice = TranslationNotice.for_agreement(ReaderLanguage("de"))

        with translation.override("fr"):
            assert isinstance(notice.text, str)
            assert (
                notice.text
                == TranslationNotice.for_agreement(ReaderLanguage("de")).text
            )


class TestTranslationNoticeForTheOriginal:
    """The words on the original that lead back to a translation."""

    def test_it_is_built_in_the_language_of_the_reader(self):
        german = TranslationNotice.for_original(ReaderLanguage("de"), "de")
        english = TranslationNotice.for_original(ReaderLanguage("en"), "de")

        assert german.text != english.text
        assert german.link_label != english.link_label

    def test_it_names_the_language_of_the_original_and_of_the_translation(self):
        notice = TranslationNotice.for_original(ReaderLanguage("fr"), "de")

        assert notice.original_language == SiteLanguages.name(SiteLanguages.main())
        assert notice.original_language in notice.text
        assert SiteLanguages.name("de") in notice.text

    def test_it_is_not_the_notice_of_a_translation(self):
        reader = ReaderLanguage("de")

        assert (
            TranslationNotice.for_original(reader, "de").text
            != TranslationNotice.for_document(reader).text
        )


@pytest.mark.usefixtures("site_languages")
class TestTranslationNoticeComponent:
    """The component that draws the notice."""

    def draw(self, **context):
        return render_to_string(
            "tests/translation_notice.html", {"original": "", **context}
        )

    def test_it_draws_an_info_alert_with_the_text_and_the_link(self):
        notice = TranslationNotice.for_document(ReaderLanguage("de"))

        drawn = self.draw(notice=notice, original="/legal/terms/?original=1")

        assert notice.text in drawn
        assert 'href="/legal/terms/?original=1"' in drawn
        assert "alert-info" in drawn

    def test_it_draws_no_link_without_an_address(self):
        notice = TranslationNotice.for_document(ReaderLanguage("de"))

        drawn = self.draw(notice=notice)

        assert notice.text in drawn
        assert "<a " not in drawn
