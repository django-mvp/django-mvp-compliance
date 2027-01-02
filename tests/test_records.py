"""Tests for mvp_compliance.records."""

import dataclasses
from datetime import UTC, datetime, timedelta
from unittest import mock

import pytest
from django.contrib.auth import get_user_model
from django.test import override_settings
from django.utils import timezone

from mvp_compliance.models import Translation
from mvp_compliance.records import (
    AcceptanceEntry,
    PersonalRecord,
    produce,
    resolve_subject,
)
from tests.factories import (
    AcceptanceFactory,
    DocumentFactory,
    TranslationFactory,
    UserFactory,
    VersionFactory,
)


@pytest.mark.django_db
class TestProduce:
    def test_the_answer_contains_every_acceptance_with_its_document_version_and_moment(
        self,
    ):
        privacy = DocumentFactory(name="Privacy policy")
        terms = DocumentFactory(name="Terms")
        privacy_v1 = VersionFactory(document=privacy)
        privacy_v1.publish()
        terms_v1 = VersionFactory(document=terms)
        terms_v1.publish()

        someone = UserFactory()
        privacy_acceptance = AcceptanceFactory(user=someone, version=privacy_v1)
        terms_acceptance = AcceptanceFactory(user=someone, version=terms_v1)

        record = produce(str(someone.pk))

        entries = record.sections[0].entries
        assert len(entries) == 2
        by_document = {entry.document: entry for entry in entries}
        assert by_document["Privacy policy"].version == privacy_v1.number
        assert (
            by_document["Privacy policy"].accepted_at == privacy_acceptance.accepted_at
        )
        assert by_document["Terms"].version == terms_v1.number
        assert by_document["Terms"].accepted_at == terms_acceptance.accepted_at

    def test_it_contains_nothing_belonging_to_anybody_else(self):
        people_and_documents = {}
        for name in ("Privacy policy", "Terms", "Cookie policy"):
            document = DocumentFactory(name=name)
            version = VersionFactory(document=document)
            version.publish()
            person = UserFactory()
            AcceptanceFactory(user=person, version=version)
            people_and_documents[name] = person

        second = people_and_documents["Terms"]
        record = produce(str(second.pk))

        entries = record.sections[0].entries
        assert record.subject == str(second.pk)
        assert [entry.document for entry in entries] == ["Terms"]

    def test_every_acceptance_of_one_document_appears(self):
        privacy = DocumentFactory(name="Privacy policy")
        v1 = VersionFactory(document=privacy)
        v1.publish()
        someone = UserFactory()
        AcceptanceFactory(user=someone, version=v1)

        v2 = VersionFactory(document=privacy)
        v2.publish()
        AcceptanceFactory(user=someone, version=v2)

        v3 = VersionFactory(document=privacy)
        v3.publish()
        AcceptanceFactory(user=someone, version=v3)

        record = produce(str(someone.pk))

        entries = record.sections[0].entries
        assert len(entries) == 3
        assert {entry.version for entry in entries} == {
            v1.number,
            v2.number,
            v3.number,
        }

    def test_each_entry_carries_its_versions_id(self):
        someone = UserFactory()
        versions = []
        for _ in range(2):
            version = VersionFactory()
            version.publish()
            AcceptanceFactory(user=someone, version=version)
            versions.append(version)

        entries = produce(str(someone.pk)).sections[0].entries

        assert {entry.version_id for entry in entries} == {v.pk for v in versions}

    def test_a_person_with_no_records_gets_an_answer(self):
        record = produce("nobody-the-package-has-ever-heard-of")

        assert record.is_empty is True
        assert record.sections[0].entries == ()

    def test_the_same_answer_twice(self):
        someone = UserFactory()
        version = VersionFactory()
        version.publish()
        AcceptanceFactory(user=someone, version=version)

        with mock.patch("django.utils.timezone.now") as now:
            now.side_effect = [
                datetime(2026, 1, 1, tzinfo=UTC),
                datetime(2099, 1, 1, tzinfo=UTC),
            ]
            first = produce(str(someone.pk))
            second = produce(str(someone.pk))

        assert first == second
        assert now.call_count == 0

    def test_it_costs_a_fixed_number_of_queries(self, django_assert_num_queries):
        someone = UserFactory()
        for _ in range(2):
            version = VersionFactory()
            version.publish()
            AcceptanceFactory(user=someone, version=version)

        with django_assert_num_queries(1) as at_two_documents:
            produce(str(someone.pk))

        for _ in range(8):  # ten documents total
            version = VersionFactory()
            version.publish()
            AcceptanceFactory(user=someone, version=version)

        with django_assert_num_queries(1) as at_ten_documents:
            produce(str(someone.pk))

        assert len(at_two_documents.captured_queries) == len(
            at_ten_documents.captured_queries
        )

    def test_a_further_kind_of_record_would_not_change_the_answer(self):
        field_names = {field.name for field in dataclasses.fields(PersonalRecord)}
        assert field_names == {"subject", "sections"}


@pytest.mark.django_db
class TestNamingAPerson:
    def test_an_accounts_login_name_resolves_to_its_identifier(self):
        someone = UserFactory(username="alice")

        assert resolve_subject("alice") == str(someone.pk)

    def test_an_accounts_email_resolves_to_its_identifier(self):
        someone = UserFactory(email="alice@example.com")

        assert resolve_subject("alice@example.com") == str(someone.pk)

    def test_an_email_match_is_case_insensitive(self):
        someone = UserFactory(email="alice@example.com")

        assert resolve_subject("ALICE@EXAMPLE.COM") == str(someone.pk)

    def test_text_matching_neither_resolves_to_itself(self):
        assert (
            resolve_subject("nobody-the-package-has-ever-heard-of")
            == "nobody-the-package-has-ever-heard-of"
        )


@pytest.mark.django_db
class TestWording:
    def test_the_wording_is_what_was_stored_at_publication(self):
        version = VersionFactory(markdown="# Privacy policy\n\nSome wording.")
        version.publish()
        someone = UserFactory()
        AcceptanceFactory(user=someone, version=version)

        record = produce(str(someone.pk))

        entry = record.sections[0].entries[0]
        assert entry.wording == version.html

    def test_a_superseded_versions_wording_is_the_superseded_one(self):
        document = DocumentFactory()
        v1 = VersionFactory(document=document, markdown="Original wording")
        v1.publish()
        someone = UserFactory()
        AcceptanceFactory(user=someone, version=v1)

        v2 = VersionFactory(document=document, markdown="Revised wording")
        v2.publish()

        record = produce(str(someone.pk))

        entry = record.sections[0].entries[0]
        assert entry.wording == v1.html
        assert entry.wording != v2.html

    def test_each_entry_carries_its_own_versions_wording(self):
        document = DocumentFactory()
        someone = UserFactory()
        versions = []
        for n in range(3):
            version = VersionFactory(document=document, markdown=f"Wording {n}")
            version.publish()
            AcceptanceFactory(user=someone, version=version)
            versions.append(version)

        record = produce(str(someone.pk))

        entries = record.sections[0].entries
        assert len(entries) == 3
        by_version_number = {entry.version: entry for entry in entries}
        for version in versions:
            assert by_version_number[version.number].wording == version.html

    def test_nothing_is_rendered_when_an_answer_is_produced(self):
        version = VersionFactory(markdown="# Privacy policy\n\nSome wording.")
        version.publish()
        stored_html = version.html
        someone = UserFactory()
        AcceptanceFactory(user=someone, version=version)

        with override_settings(
            MVP_COMPLIANCE_RENDERER="tests.test_models.UppercaseRenderer"
        ):
            record = produce(str(someone.pk))

        entry = record.sections[0].entries[0]
        assert entry.wording == stored_html
        assert entry.wording != stored_html.upper()


@pytest.mark.django_db
class TestSurvivingRecords:
    def test_the_answer_still_names_the_person_version_and_moment(self):
        someone = UserFactory()
        version = VersionFactory(document=DocumentFactory(name="Privacy policy"))
        version.publish()
        acceptance = AcceptanceFactory(user=someone, version=version)
        subject = acceptance.subject

        someone.delete()

        record = produce(subject)

        entries = record.sections[0].entries
        assert len(entries) == 1
        entry = entries[0]
        assert record.subject == subject
        assert entry.document == "Privacy policy"
        assert entry.version == version.number
        assert entry.accepted_at == acceptance.accepted_at
        assert entry.wording == version.html

    def test_the_other_setting_leaves_nothing_to_produce(self):
        someone = UserFactory()
        version = VersionFactory()
        version.publish()
        acceptance = AcceptanceFactory(user=someone, version=version)
        subject = acceptance.subject

        with override_settings(
            MVP_COMPLIANCE_ACCEPTANCES_SURVIVE_ACCOUNT_REMOVAL=False
        ):
            someone.delete()

        record = produce(subject)

        assert record.is_empty is True

    def test_a_mix_of_people_with_and_without_accounts(self):
        gone = UserFactory()
        gone_version = VersionFactory(document=DocumentFactory(name="Gone's document"))
        gone_version.publish()
        gone_acceptance = AcceptanceFactory(user=gone, version=gone_version)
        gone_subject = gone_acceptance.subject
        gone.delete()

        still_here = UserFactory()
        still_here_version = VersionFactory(
            document=DocumentFactory(name="Still here's document")
        )
        still_here_version.publish()
        AcceptanceFactory(user=still_here, version=still_here_version)

        record = produce(gone_subject)

        entries = record.sections[0].entries
        assert record.subject == gone_subject
        assert [entry.document for entry in entries] == ["Gone's document"]


@pytest.mark.django_db
class TestCoverage:
    def test_a_full_and_an_empty_answer_carry_the_same_statement(self):
        someone = UserFactory()
        version = VersionFactory()
        version.publish()
        AcceptanceFactory(user=someone, version=version)

        full = produce(str(someone.pk))
        empty = produce("nobody-the-package-has-ever-heard-of")

        assert not full.is_empty
        assert empty.is_empty
        assert str(full.coverage)
        assert str(full.coverage) == str(empty.coverage)


@pytest.mark.django_db
class TestResolveSubjectWithoutAnEmailField:
    def test_a_user_model_with_no_email_field_reads_the_text_as_the_subject(self):
        from django.core.exceptions import FieldDoesNotExist

        user_model = get_user_model()
        get_field = user_model._meta.get_field

        def without_email(name, *args, **kwargs):
            if name == "email":
                raise FieldDoesNotExist(name)
            return get_field(name, *args, **kwargs)

        with mock.patch.object(user_model._meta, "get_field", without_email):
            assert resolve_subject("41") == "41"


NOTICE = "Dies ist eine Übersetzung. Das Original gilt."


def put_live_at(version, moment, language="de", **fields):
    """Put a wording of ``version`` live in ``language`` as of ``moment``."""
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


@pytest.mark.django_db
@pytest.mark.usefixtures("site_languages")
class TestAnAcceptanceGivenOnATranslation:
    """What was shown is found from the history of the wording (FR-014, FR-015)."""

    @pytest.fixture(autouse=True)
    def wordings(self, site_languages):
        self.now = timezone.now()
        self.version = VersionFactory(summary="What changed")
        self.version.publish()
        self.first = put_live_at(
            self.version,
            self.now - timedelta(days=10),
            markdown="Erste Fassung",
            summary="Erste Zusammenfassung",
        )
        self.second = put_live_at(
            self.version,
            self.now - timedelta(days=2),
            markdown="Korrigierte Fassung",
            summary="Korrigierte Zusammenfassung",
        )

    def produced_for(self, moment):
        acceptance = agreed_in_german(self.version, moment)
        (entry,) = produce(acceptance.subject).sections[0].entries
        return entry

    def test_it_carries_the_language_the_notice_and_the_wording_live_then(self):
        entry = self.produced_for(self.now - timedelta(days=5))

        assert entry.language == "de"
        assert entry.notice == NOTICE
        assert entry.translated_wording == self.first.html
        assert entry.translated_summary == "Erste Zusammenfassung"

    def test_a_correction_made_after_it_is_never_chosen(self):
        entry = self.produced_for(self.now - timedelta(days=5))

        assert entry.translated_wording != self.second.html

    def test_a_wording_live_at_that_moment_is_chosen_over_the_one_it_replaced(self):
        entry = self.produced_for(self.second.published_at)

        assert entry.translated_wording == self.second.html
        assert entry.translated_summary == "Korrigierte Zusammenfassung"

    def test_a_wording_put_live_after_it_is_never_chosen_so_none_is_shown(self):
        entry = self.produced_for(self.first.published_at - timedelta(seconds=1))

        assert (entry.language, entry.notice) == ("de", NOTICE)
        assert (entry.translated_wording, entry.translated_summary) == ("", "")

    def test_a_draft_is_never_chosen(self):
        draft = TranslationFactory(version=self.version, language="fr")
        acceptance = AcceptanceFactory(
            version=self.version,
            language="fr",
            translation_notice=NOTICE,
            accepted_at=self.now,
        )

        (entry,) = produce(acceptance.subject).sections[0].entries

        assert draft.published_at is None
        assert entry.language == "fr"
        assert entry.translated_wording == ""

    def test_a_language_the_site_no_longer_offers_still_produces_what_was_shown(self):
        acceptance = agreed_in_german(self.version, self.now - timedelta(days=5))

        with override_settings(LANGUAGES=[("en", "English")]):
            (entry,) = produce(acceptance.subject).sections[0].entries

        assert entry.translated_wording == self.first.html

    def test_it_names_the_language_for_the_reader_of_the_page(self):
        entry = self.produced_for(self.now)

        assert entry.language_name == "German"

    def test_it_costs_two_queries_however_many_were_given_on_a_translation(
        self, django_assert_num_queries
    ):
        someone = UserFactory()
        agreed_in_german(self.version, self.now, user=someone)
        with django_assert_num_queries(2):
            produce(str(someone.pk))

        for _ in range(3):
            other = VersionFactory()
            other.publish()
            put_live_at(other, self.now - timedelta(days=1))
            agreed_in_german(other, self.now, user=someone)

        with django_assert_num_queries(2):
            (section,) = produce(str(someone.pk)).sections

        assert len(section.entries) == 4
        assert all(entry.translated_wording for entry in section.entries)


@pytest.mark.django_db
@pytest.mark.usefixtures("site_languages")
class TestAnAcceptanceGivenOnTheOriginal:
    def test_it_carries_nothing_of_a_translation_at_the_cost_it_had(
        self, django_assert_num_queries
    ):
        someone = UserFactory()
        version = VersionFactory()
        version.publish()
        put_live_at(version, timezone.now() - timedelta(days=1))
        AcceptanceFactory(user=someone, version=version)

        with django_assert_num_queries(1):
            (section,) = produce(str(someone.pk)).sections

        (entry,) = section.entries
        assert (entry.language, entry.notice) == ("", "")
        assert (entry.translated_wording, entry.translated_summary) == ("", "")
        assert entry.language_name == ""

    def test_an_entry_built_without_the_new_fields_still_builds(self):
        entry = AcceptanceEntry(
            "Terms", "2026.1", 1, datetime(2026, 1, 1, tzinfo=UTC), None, "<p>x</p>"
        )

        assert entry.language == ""
