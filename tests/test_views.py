"""Tests for mvp_compliance.views."""

import io
import logging
import re
import tempfile
import time
import zipfile
from contextlib import nullcontext
from datetime import timedelta
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlencode, urlsplit

import pytest
from allauth.account.internal.flows.login import AUTHENTICATION_METHODS_SESSION_KEY
from django.apps import apps
from django.core.exceptions import ImproperlyConfigured
from django.core.files.base import ContentFile
from django.core.management import call_command
from django.db import DatabaseError, connection
from django.template.loader import render_to_string
from django.templatetags.static import static
from django.test import Client, modify_settings, override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import NoReverseMatch, reverse
from django.utils import timezone, translation
from django.utils.formats import date_format
from django.utils.html import escape
from mvp.menus import AccountCenterMenu, AppMenu

import mvp_compliance
from mvp_compliance.exceptions import PersonalDataError
from mvp_compliance.models import (
    Acceptance,
    Disclosure,
    Document,
    RecordError,
    SiteLanguages,
    TranslationShown,
    Version,
)
from mvp_compliance.personal_data import PersonalData
from mvp_compliance.reading import ReaderLanguage, TranslationNotice
from mvp_compliance.records import produce
from mvp_compliance.rendering import MarkdownRenderer
from mvp_compliance.signals import account_deleted, personal_data_copied
from mvp_compliance.views import AgreementView
from tests.conftest import agreement_address
from tests.factories import (
    AcceptanceFactory,
    DocumentFactory,
    NoteFactory,
    TranslationFactory,
    UserFactory,
    VersionFactory,
    published,
)
from tests.models import Note
from tests.test_admin import (
    catalog_entries,
    python_translatable_strings,
    template_translatable_strings,
)


def document_address(document):
    return reverse("mvp_compliance:document", args=[document.slug])


def version_address(document, number):
    """The document's page showing the published version numbered ``number``."""
    return f"{document_address(document)}?version={number}"


def lead_addresses(document, first, second):
    """The document page and the page showing each version of ``document``."""
    return [
        document_address(document),
        version_address(document, first.number),
        version_address(document, second.number),
    ]


@pytest.mark.django_db
class TestVersionLead:
    """FS-004 US-1, US-5: the line under a page's name is ``v<number> - <date>``,
    continued with ``· Agreed on <date>`` for a visitor who accepted that version."""

    @staticmethod
    def line(version):
        return f"v{version.number} - " + date_format(
            timezone.localdate(version.published_at)
        )

    def test_an_anonymous_visitor_sees_the_number_and_publication_date(self, client):
        document = DocumentFactory()
        first = published(document, "First wording")
        second = published(document, "Second wording")

        for address, version in zip(
            lead_addresses(document, first, second),
            [second, first, second],
            strict=True,
        ):
            content = client.get(address).content.decode()
            assert self.line(version) in content
            assert "Agreed on" not in content
            assert "in force since" not in content

    def test_a_signed_in_user_with_no_acceptance_of_the_version_sees_no_agreement(
        self, client
    ):
        document = DocumentFactory()
        first = published(document, "First wording")
        second = published(document, "Second wording")
        client.force_login(UserFactory())

        for address in lead_addresses(document, first, second):
            assert "Agreed on" not in client.get(address).content.decode()

    def test_a_user_who_accepted_the_version_sees_the_date_they_agreed(self, client):
        document = DocumentFactory()
        first = published(document, "First wording")
        second = published(document, "Second wording")
        user = UserFactory()
        agreed = timezone.now() - timedelta(days=3)
        AcceptanceFactory(user=user, version=second, accepted_at=agreed)
        client.force_login(user)
        expected = (
            f"{self.line(second)} · Agreed on {date_format(timezone.localdate(agreed))}"
        )

        for address in [
            document_address(document),
            version_address(document, second.number),
        ]:
            assert expected in client.get(address).content.decode()
        assert first.number != second.number

    @override_settings(USE_TZ=False)
    def test_a_site_that_stores_naive_datetimes_shows_both_dates(self, client):
        document = DocumentFactory()
        version = published(document)
        user = UserFactory()
        agreed = timezone.now() - timedelta(days=3)
        AcceptanceFactory(user=user, version=version, accepted_at=agreed)
        client.force_login(user)

        response = client.get(document_address(document))

        assert timezone.is_naive(version.published_at)
        assert response.status_code == 200
        expected = (
            f"v{version.number} - {date_format(version.published_at)}"
            f" · Agreed on {date_format(agreed)}"
        )
        assert expected in response.content.decode()

    def test_a_superseded_version_carries_the_agreement_in_the_same_format(
        self, client
    ):
        document = DocumentFactory()
        first = published(document, "First wording")
        published(document, "Second wording")
        user = UserFactory()
        AcceptanceFactory(user=user, version=first)
        client.force_login(user)

        content = client.get(version_address(document, first.number)).content.decode()

        assert f"{self.line(first)} · Agreed on " in content

    def test_an_acceptance_of_another_version_of_the_document_is_not_shown(
        self, client
    ):
        document = DocumentFactory()
        first = published(document, "First wording")
        second = published(document, "Second wording")
        user = UserFactory()
        AcceptanceFactory(user=user, version=first)
        client.force_login(user)

        assert (
            "Agreed on" not in client.get(document_address(document)).content.decode()
        )
        assert (
            "Agreed on"
            not in client.get(version_address(document, second.number)).content.decode()
        )

    def test_another_persons_acceptance_is_not_shown(self, client):
        document = DocumentFactory()
        version = published(document)
        AcceptanceFactory(user=UserFactory(), version=version)
        client.force_login(UserFactory())

        assert (
            "Agreed on" not in client.get(document_address(document)).content.decode()
        )

    @pytest.mark.parametrize("with_version", [False, True])
    def test_the_query_count_does_not_grow_with_versions_or_acceptances(
        self, client, django_assert_num_queries, with_version
    ):
        user = UserFactory()
        client.force_login(user)

        def address(document, version):
            return (
                version_address(document, version.number)
                if with_version
                else document_address(document)
            )

        one = DocumentFactory()
        only = published(one)
        AcceptanceFactory(user=user, version=only)
        many = DocumentFactory()
        latest = None
        for n in range(5):
            latest = published(many, f"Wording {n}")
            AcceptanceFactory(user=user, version=latest)
        client.get(address(one, only))  # warm caches

        with CaptureQueriesContext(connection) as single:
            client.get(address(one, only))
        with django_assert_num_queries(len(single)):
            client.get(address(many, latest))

    def test_an_anonymous_visit_costs_no_acceptance_query(self, client):
        document = DocumentFactory()
        published(document)
        client.get(document_address(document))  # warm caches

        with CaptureQueriesContext(connection) as anonymous:
            client.get(document_address(document))

        assert not [q for q in anonymous if "acceptance" in q["sql"].lower()]


@pytest.mark.django_db
class TestDocumentView:
    """A visitor reads the version in force, or any published version by number, at
    one canonical address (FS-004 US-1, US-2)."""

    def test_anonymous_visitor_reads_the_stored_html_byte_for_byte(self, client):
        document = DocumentFactory(slug="privacy-policy")
        version = published(document, "Some **bold** wording")

        response = client.get(reverse("mvp_compliance:document", args=[document.slug]))

        assert response.status_code == 200
        assert version.html in response.content.decode()

    def test_nothing_renders_markdown_while_the_page_is_served(self, client):
        document = DocumentFactory()
        version = published(document, "Some **bold** wording")

        with patch.object(
            MarkdownRenderer, "render", side_effect=AssertionError("rendered")
        ):
            response = client.get(
                reverse("mvp_compliance:document", args=[document.slug])
            )

        assert response.status_code == 200
        assert version.html in response.content.decode()

    def test_the_page_names_the_document_version_and_date_in_force(self, client):
        document = DocumentFactory(name="Privacy policy")
        version = published(document)

        response = client.get(reverse("mvp_compliance:document", args=[document.slug]))

        content = response.content.decode()
        assert "Privacy policy" in content
        assert f"v{version.number} - " in content
        assert date_format(timezone.localdate(version.published_at)) in content

    def test_the_breadcrumb_trail_is_the_documents_name_alone(self, client):
        document = DocumentFactory(name="Privacy policy")
        published(document)

        response = client.get(reverse("mvp_compliance:document", args=[document.slug]))

        assert response.context["page"]["breadcrumbs"] == [{"text": "Privacy policy"}]

    def test_the_page_renders_in_the_shell_with_no_project_template(self, client):
        document = DocumentFactory()
        published(document)

        response = client.get(reverse("mvp_compliance:document", args=[document.slug]))

        names = [template.name for template in response.templates]
        assert names[0] == "mvp_compliance/document_detail.html"
        assert "page_view.html" in names
        assert "mvp/base.html" in names

    def test_a_later_publication_shows_at_the_same_address(self, client):
        document = DocumentFactory()
        published(document, "First wording")
        address = reverse("mvp_compliance:document", args=[document.slug])
        second = published(document, "Second wording")

        content = client.get(address).content.decode()

        assert second.html in content
        assert "First wording" not in content
        assert f"v{second.number} - " in content

    def test_a_document_with_only_a_draft_is_not_found_for_everybody(
        self, client, django_user_model
    ):
        document = DocumentFactory()
        VersionFactory(document=document)
        address = reverse("mvp_compliance:document", args=[document.slug])
        signed_in = django_user_model.objects.create_user("reader", password="pw")
        staff = django_user_model.objects.create_user(
            "editor", password="pw", is_staff=True, is_superuser=True
        )

        assert client.get(address).status_code == 404
        client.force_login(signed_in)
        assert client.get(address).status_code == 404
        client.force_login(staff)
        assert client.get(address).status_code == 404

    def test_an_unknown_slug_is_not_found_for_everybody(
        self, client, django_user_model
    ):
        address = reverse("mvp_compliance:document", args=["no-such-document"])
        staff = django_user_model.objects.create_user(
            "editor", password="pw", is_staff=True, is_superuser=True
        )

        assert client.get(address).status_code == 404
        client.force_login(staff)
        assert client.get(address).status_code == 404

    def test_markup_in_a_document_name_is_escaped(self, client):
        document = DocumentFactory(name="<script>alert(1)</script>")
        published(document)

        content = client.get(
            reverse("mvp_compliance:document", args=[document.slug])
        ).content.decode()

        assert "<script>alert(1)</script>" not in content
        assert "&lt;script&gt;alert(1)&lt;/script&gt;" in content

    def test_the_query_count_does_not_grow_with_the_versions_published(
        self, client, django_assert_num_queries
    ):
        one = DocumentFactory()
        published(one)
        many = DocumentFactory()
        for n in range(5):
            published(many, f"Wording {n}")
        client.get(reverse("mvp_compliance:document", args=[one.slug]))  # warm caches

        with CaptureQueriesContext(connection) as single:
            client.get(reverse("mvp_compliance:document", args=[one.slug]))
        with django_assert_num_queries(len(single)):
            client.get(reverse("mvp_compliance:document", args=[many.slug]))

    def test_no_link_or_button_to_edit_or_delete_is_drawn(
        self, client, django_user_model
    ):
        document = DocumentFactory()
        published(document)
        staff = django_user_model.objects.create_user(
            "editor", password="pw", is_staff=True, is_superuser=True
        )
        client.force_login(staff)

        response = client.get(reverse("mvp_compliance:document", args=[document.slug]))

        assert response.context["directory"] == {}
        content = response.content.decode()
        assert "/change/" not in content
        assert "/delete/" not in content

    def test_the_version_parameter_shows_that_published_versions_stored_html(
        self, client
    ):
        document = DocumentFactory()
        first = published(document, "First **bold** wording")
        second = published(document, "Second wording")

        content = client.get(version_address(document, first.number)).content.decode()

        assert first.html in content
        assert second.html not in content

    def test_the_version_in_forces_number_as_the_parameter_shows_the_same_page(
        self, client
    ):
        document = DocumentFactory()
        published(document, "First wording")
        current = published(document, "Second wording")

        without_param = client.get(document_address(document)).content.decode()
        with_param = client.get(
            version_address(document, current.number)
        ).content.decode()

        # The shell's sign-in link carries the address it was opened from, and its
        # sidebar id is derived from that address, so the only differences between
        # the pages are that address and the id. Each page also carries its own
        # masked CSRF token.
        sidebar_id = re.compile(r"sidebar-[0-9a-f]{12}")
        csrf_token = re.compile(r'(<meta name="csrf-token" content=")[^"]*')

        def comparable(html):
            return csrf_token.sub(r"\1", sidebar_id.sub("sidebar", html))

        assert comparable(without_param) == comparable(
            with_param.replace(f"%3Fversion%3D{current.number}", "")
        )

    def test_a_later_publication_leaves_an_earlier_versions_wording_alone(self, client):
        document = DocumentFactory()
        first = published(document, "First wording")
        address = version_address(document, first.number)
        before = client.get(address).content.decode()
        assert first.html in before

        second = published(document, "Second wording")
        after = client.get(address).content.decode()

        assert first.html in after
        assert second.html not in after

    def test_a_version_parameter_belonging_to_another_document_is_not_found(
        self, client
    ):
        mine = DocumentFactory(slug="mine")
        theirs = DocumentFactory(slug="theirs")
        published(mine)
        published(theirs, "First wording")
        other = published(theirs, "Second wording")

        response = client.get(version_address(mine, other.number))

        assert response.status_code == 404

    def test_a_version_parameter_that_was_never_published_is_not_found(self, client):
        document = DocumentFactory()
        published(document)

        response = client.get(version_address(document, "1999.1"))

        assert response.status_code == 404

    def test_a_number_no_version_has_is_not_found_for_everybody(
        self, client, django_user_model
    ):
        document = DocumentFactory()
        first = published(document)
        draft = VersionFactory(document=document)
        staff = django_user_model.objects.create_user(
            "editor", password="pw", is_staff=True, is_superuser=True
        )
        client.force_login(staff)

        next_number = (
            f"{first.number.split('.')[0]}.{int(first.number.split('.')[1]) + 1}"
        )

        assert draft.number is None
        assert client.get(version_address(document, next_number)).status_code == 404

    def test_a_document_with_only_drafts_has_no_version_parameter_page(self, client):
        document = DocumentFactory()
        VersionFactory(document=document)

        response = client.get(version_address(document, "2026.1"))

        assert response.status_code == 404

    @pytest.mark.parametrize("number", ["", "not-a-number"])
    def test_a_malformed_version_parameter_is_not_found(self, client, number):
        document = DocumentFactory()
        published(document)

        response = client.get(version_address(document, number))

        assert response.status_code == 404

    def test_the_query_count_is_the_same_with_or_without_the_parameter(
        self, client, django_assert_num_queries
    ):
        document = DocumentFactory()
        first = published(document, "First wording")
        published(document, "Second wording")
        client.get(document_address(document))  # warm caches

        with CaptureQueriesContext(connection) as without_param:
            client.get(document_address(document))
        with django_assert_num_queries(len(without_param)):
            client.get(version_address(document, first.number))


@pytest.mark.django_db
class TestSupersededVersionAlert:
    """FS-004 US-2: a superseded version's page carries one alert row with a button back
    to the version in force; the version in force shows no such alert."""

    def test_a_superseded_version_shows_one_alert_row(self, client):
        document = DocumentFactory()
        first = published(document, "First wording")
        published(document, "Second wording")

        content = client.get(version_address(document, first.number)).content.decode()

        assert content.count('role="note"') == 1

    def test_the_alert_names_the_dates_it_was_in_force(self, client):
        document = DocumentFactory()
        first = published(document, "First wording")
        second = published(document, "Second wording")
        first.refresh_from_db()

        content = client.get(version_address(document, first.number)).content.decode()

        assert date_format(timezone.localdate(first.published_at)) in content
        assert date_format(timezone.localdate(second.published_at)) in content

    def test_the_alerts_button_leads_to_the_document_page(self, client):
        document = DocumentFactory()
        first = published(document, "First wording")
        published(document, "Second wording")

        content = client.get(version_address(document, first.number)).content.decode()

        assert f'href="{document_address(document)}"' in content

    def test_the_version_in_force_shows_no_alert(self, client):
        document = DocumentFactory()
        published(document)

        content = client.get(document_address(document)).content.decode()

        assert 'role="note"' not in content

    def test_the_version_in_forces_own_number_as_the_parameter_shows_no_alert_either(
        self, client
    ):
        document = DocumentFactory()
        current = published(document)

        content = client.get(version_address(document, current.number)).content.decode()

        assert 'role="note"' not in content


def translated(document, markdown="Original wording", wording="Deutscher Text"):
    """Publish a version of ``document`` with a German translation that is live."""
    version = VersionFactory(document=document, markdown=markdown, pending=True)
    row = TranslationFactory(
        version=version, language="de", markdown=wording, live=True
    )
    version.publish()
    return version, row


def read_in(client, language, address):
    """Open ``address`` as a reader whose language is ``language``."""
    with translation.override(language):
        return client.get(address)


def wrapped_in(content, language, html):
    """Whether ``html`` is the content of an element marked ``lang=language``."""
    return bool(re.search(rf'lang="{language}"[^>]*>{re.escape(html)}', content))


@pytest.mark.django_db
@pytest.mark.usefixtures("site_languages")
class TestDocumentInTheReadersLanguage:
    """FS-016 US-1: a reader whose language has a live translation of the version
    shown is served it, with the notice and the way to the original."""

    def test_the_stored_translation_is_served_in_place_of_the_version(self, client):
        version, row = translated(DocumentFactory())

        with patch.object(
            MarkdownRenderer, "render", side_effect=AssertionError("rendered")
        ):
            response = read_in(client, "de", document_address(version.document))

        content = response.content.decode()
        assert response.status_code == 200
        assert row.html in content
        assert version.html not in content
        assert response.context["reading"] == row

    def test_the_translated_text_is_marked_with_its_language(self, client):
        version, row = translated(DocumentFactory())

        content = read_in(
            client, "de", document_address(version.document)
        ).content.decode()

        assert wrapped_in(content, "de", row.html)

    def test_the_notice_is_drawn_with_a_link_to_the_original(self, client):
        version = translated(DocumentFactory())[0]
        address = document_address(version.document)
        notice = TranslationNotice.for_document(ReaderLanguage("de"))

        response = read_in(client, "de", address)

        content = response.content.decode()
        assert response.context["notice"] == notice
        assert response.context["original_url"] == f"{address}?original=1"
        assert notice.text in content
        assert f'href="{address}?original=1">{notice.link_label}</a>' in content

    def test_the_original_is_served_at_the_same_address_on_request(self, client):
        version, row = translated(DocumentFactory())
        address = document_address(version.document)

        response = read_in(client, "de", f"{address}?original=1")

        content = response.content.decode()
        assert version.html in content
        assert row.html not in content
        assert wrapped_in(content, "en", version.html)
        assert response.context["reading"] is None
        assert response.context["original_url"] == ""

    def test_the_original_leads_back_to_the_translation(self, client):
        version = translated(DocumentFactory())[0]
        address = document_address(version.document)
        notice = TranslationNotice.for_original(ReaderLanguage("de"), "de")

        response = read_in(client, "de", f"{address}?original=1")

        content = response.content.decode()
        assert response.context["notice"] == notice
        assert response.context["translation_url"] == address
        assert f'href="{address}">{notice.link_label}</a>' in content

    def test_the_original_is_asked_for_beside_the_version(self, client):
        document = DocumentFactory()
        first, row = translated(document)
        published(document, "Second wording")
        address = version_address(document, first.number)

        shown = read_in(client, "de", address)
        original = read_in(client, "de", f"{address}&original=1")

        assert shown.context["original_url"] == f"{address}&original=1"
        assert original.context["translation_url"] == address
        assert row.html in shown.content.decode()
        assert first.html in original.content.decode()

    @pytest.mark.parametrize("language", ["fr", "en"])
    def test_a_reader_with_no_translation_is_served_the_original_alone(
        self, client, language
    ):
        version, row = translated(DocumentFactory())
        address = document_address(version.document)

        for asked in (address, f"{address}?original=1"):
            response = read_in(client, language, asked)

            content = response.content.decode()
            assert version.html in content
            assert row.html not in content
            assert wrapped_in(content, "en", version.html)
            assert response.context["reading"] is None
            assert response.context["notice"] is None
            assert response.context["original_url"] == ""
            assert response.context["translation_url"] == ""

    def test_a_superseded_version_is_served_translated_and_still_replaced(self, client):
        document = DocumentFactory()
        first, row = translated(document)
        published(document, "Second wording")

        response = read_in(client, "de", version_address(document, first.number))

        content = response.content.decode()
        notice = response.context["notice"]
        assert row.html in content
        assert content.count('role="note"') == 1
        assert (
            content.index('role="note"')
            < content.index(notice.text)
            < content.index(row.html)
        )

    def test_a_version_is_served_its_own_translation_never_another(self, client):
        document = DocumentFactory()
        first = translated(document, "First wording", "Erster Text")[0]
        published(document, "Second wording")

        response = read_in(client, "de", document_address(document))

        assert response.context["reading"] is None
        assert response.context["notice"] is None
        assert first.html not in response.content.decode()

    def test_a_regional_reader_is_served_the_general_translation(self, client):
        version, row = translated(DocumentFactory())

        response = read_in(client, "de-at", document_address(version.document))

        assert row.html in response.content.decode()

    def test_a_translation_of_a_pending_version_is_not_served(self, client):
        document = DocumentFactory()
        current = published(document, "First wording")
        pending = VersionFactory(document=document, pending=True)
        row = TranslationFactory(version=pending, language="de", live=True)

        response = read_in(client, "de", document_address(document))

        assert current.html in response.content.decode()
        assert row.html not in response.content.decode()
        assert response.context["reading"] is None

    def test_a_translation_in_a_language_no_longer_offered_is_not_served(self, client):
        version, row = translated(DocumentFactory())

        with override_settings(LANGUAGES=[("en", "English"), ("fr", "French")]):
            response = read_in(client, "de", document_address(version.document))

        assert version.html in response.content.decode()
        assert row.html not in response.content.decode()
        assert response.context["notice"] is None

    def test_a_translation_in_the_main_language_is_not_served(self, client):
        version, row = translated(DocumentFactory())

        with override_settings(LANGUAGE_CODE="de"):
            response = read_in(client, "de", document_address(version.document))

        assert version.html in response.content.decode()
        assert row.html not in response.content.decode()
        assert response.context["notice"] is None

    def test_a_corrected_wording_is_served_never_the_earlier_one(self, client):
        version, earlier = translated(DocumentFactory())
        corrected = TranslationFactory(
            version=version, language="de", markdown="Korrigierter Text", live=True
        )

        content = read_in(
            client, "de", document_address(version.document)
        ).content.decode()

        assert corrected.html in content
        assert earlier.html not in content

    def test_a_notice_is_served_like_any_document(self, client):
        version, row = translated(DocumentFactory(kind=Document.Kind.NOTICE))

        response = read_in(client, "de", document_address(version.document))

        assert row.html in response.content.decode()
        assert response.context["notice"] == TranslationNotice.for_document(
            ReaderLanguage("de")
        )

    def test_the_query_count_is_the_same_whether_or_not_a_translation_is_served(
        self, client, django_assert_num_queries
    ):
        plain = DocumentFactory()
        published(plain)
        version = translated(DocumentFactory())[0]
        address = document_address(version.document)
        read_in(client, "de", document_address(plain))  # warm caches

        with CaptureQueriesContext(connection) as none_to_serve:
            read_in(client, "de", document_address(plain))
        with CaptureQueriesContext(connection) as main_language_reader:
            read_in(client, "en", document_address(plain))
        with django_assert_num_queries(len(none_to_serve)):
            read_in(client, "de", address)
        with django_assert_num_queries(len(none_to_serve)):
            read_in(client, "de", f"{address}?original=1")

        assert len(none_to_serve) == len(main_language_reader) + 1


@pytest.mark.django_db
class TestDocumentOnASiteOfOneLanguage:
    """FS-016 US-1: a site that offers no other language is served as before."""

    @pytest.mark.parametrize("languages", [None, [("en", "English")]])
    def test_the_original_is_served_and_nothing_more_is_read(self, client, languages):
        with override_settings(LANGUAGES=[("en", "English"), ("de", "German")]):
            version, row = translated(DocumentFactory())
        address = document_address(version.document)
        site = override_settings(LANGUAGES=languages) if languages else nullcontext()

        with site:
            read_in(client, "en", address)  # warm caches
            with CaptureQueriesContext(connection) as main_language_reader:
                read_in(client, "en", address)
            with CaptureQueriesContext(connection) as german_reader:
                response = read_in(client, "de", address)

        assert version.html in response.content.decode()
        assert row.html not in response.content.decode()
        assert response.context["notice"] is None
        assert len(german_reader) == len(main_language_reader)


@pytest.mark.django_db
class TestVersionSwitcher:
    """FS-004 US-3: every document page carries a version switcher among its
    actions, listing every published version newest first, the version shown
    marked active."""

    @staticmethod
    def switcher(client, address):
        content = client.get(address).content.decode()
        start = content.find("data-mvp-dropdown")
        if start == -1:
            return content, ""
        end = content.find('id="document-list"', start)
        return content, content[start:end] if end != -1 else content[start:]

    def test_every_published_version_is_listed_newest_first(self, client):
        document = DocumentFactory()
        first = published(document, "First wording")
        second = published(document, "Second wording")
        third = published(document, "Third wording")

        _content, switcher = self.switcher(client, document_address(document))

        addresses = [
            f'href="{version_address(document, version.number)}"'
            for version in (third, second, first)
        ]
        positions = [switcher.index(address) for address in addresses]
        assert positions == sorted(positions)

    def test_a_draft_is_not_listed(self, client):
        document = DocumentFactory()
        published(document)
        VersionFactory(document=document, markdown="Unpublished wording")

        _content, switcher = self.switcher(client, document_address(document))

        # The slice also reaches the shell's sign-in link, so count version links.
        assert switcher.count("?version=") == 1

    def test_the_switcher_is_present_on_a_single_version_document(self, client):
        document = DocumentFactory()
        published(document)

        _content, switcher = self.switcher(client, document_address(document))

        assert switcher != ""

    def test_the_shown_version_is_marked_active(self, client):
        document = DocumentFactory()
        first = published(document, "First wording")
        second = published(document, "Second wording")

        _content, switcher = self.switcher(
            client, version_address(document, first.number)
        )

        assert (
            f'href="{version_address(document, first.number)}" class="menu-active" aria-current="page"'
            in switcher
        )
        assert (
            f'href="{version_address(document, second.number)}" class="menu-active"'
            not in switcher
        )

    def test_the_current_version_is_marked_active_with_no_parameter(self, client):
        document = DocumentFactory()
        published(document, "First wording")
        current = published(document, "Second wording")

        _content, switcher = self.switcher(client, document_address(document))

        assert (
            f'href="{version_address(document, current.number)}" class="menu-active" aria-current="page"'
            in switcher
        )

    def test_the_triggers_text_is_the_version_shown(self, client):
        document = DocumentFactory()
        first = published(document, "First wording")
        published(document, "Second wording")

        content = client.get(version_address(document, first.number)).content.decode()

        assert f"<span>v{first.number}</span>" in content


def comparison_address(document, older, newer):
    """The comparison of two versions of ``document``, by number."""
    query = urlencode({"from": older.number, "to": newer.number})
    return f"{reverse('mvp_compliance:comparison', args=[document.slug])}?{query}"


def marked_text(response):
    """The marked-up text of a comparison page, between its wrapping tags."""
    found = re.search(
        r'class="[^"]*compliance-comparison[^"]*"[^>]*>(.*?)</div>',
        response.content.decode(),
        re.DOTALL,
    )
    assert found, "the page holds no comparison"
    return found.group(1)


@pytest.fixture
def staff_client():
    client = Client()
    client.force_login(UserFactory(is_staff=True, is_superuser=True))
    return client


@pytest.mark.django_db
class TestComparisonPage:
    """FS-005 US-1: two published versions of a
    document compared on a page anyone can read, at an address that names them."""

    def test_anonymous_visitor_reads_it_and_both_versions_are_linked(self, client):
        document = DocumentFactory()
        first = published(document, "First wording")
        second = published(document, "Second wording")

        response = client.get(comparison_address(document, first, second))

        content = response.content.decode()
        assert response.status_code == 200
        assert f'href="{version_address(document, first.number)}"' in content
        assert f'href="{version_address(document, second.number)}"' in content

    def test_the_reversed_order_gives_the_same_page(self, client):
        document = DocumentFactory()
        first = published(document, "First wording")
        second = published(document, "Second wording")

        forward = client.get(comparison_address(document, first, second))
        backward = client.get(comparison_address(document, second, first))

        assert backward.status_code == 200
        assert marked_text(backward) == marked_text(forward)
        assert backward.context["comparison"].older == first
        assert backward.context["comparison"].newer == second

    def test_the_same_address_gives_the_same_output_after_a_newer_publication(
        self, client
    ):
        document = DocumentFactory()
        first = published(document, "One wording of this clause")
        second = published(document, "Another wording of this clause")
        address = comparison_address(document, first, second)
        before = marked_text(client.get(address))

        published(document, "A third wording of the whole page")

        assert marked_text(client.get(address)) == before

    def test_the_page_renders_in_the_shell_with_no_project_template(self, client):
        document = DocumentFactory()
        first = published(document, "First wording")
        second = published(document, "Second wording")

        response = client.get(comparison_address(document, first, second))

        assert "mvp_compliance/comparison.html" in [t.name for t in response.templates]
        assert 'id="document-list"' in response.content.decode()

    def test_from_equal_to_shows_the_no_differences_alert(self, client):
        document = DocumentFactory()
        first = published(document, "First wording")
        published(document, "Second wording")

        response = client.get(comparison_address(document, first, first))

        assert response.status_code == 200
        assert "data-comparison-same" in response.content.decode()

    def test_two_versions_that_differ_show_no_such_alert(self, client):
        document = DocumentFactory()
        first = published(document, "First wording")
        second = published(document, "Second wording")

        response = client.get(comparison_address(document, first, second))

        assert "data-comparison-same" not in response.content.decode()

    def test_a_failing_renderer_does_not_stop_the_page(self, client):
        document = DocumentFactory()
        first = published(document, "First wording")
        second = published(document, "Second wording")

        with (
            patch.object(MarkdownRenderer, "render", side_effect=RuntimeError),
            patch("markdown.markdown", side_effect=RuntimeError),
        ):
            response = client.get(comparison_address(document, first, second))

        assert response.status_code == 200

    @pytest.fixture(params=["anonymous", "staff"])
    def visitor(self, request, client, staff_client):
        return client if request.param == "anonymous" else staff_client

    def test_a_drafts_number_answers_404(self, visitor):
        document = DocumentFactory()
        first = published(document, "First wording")
        published(document, "Second wording")
        draft = VersionFactory(document=document, markdown="Unpublished wording")
        draft.refresh_from_db()
        query = urlencode({"from": first.number, "to": draft.number})

        response = visitor.get(
            f"{reverse('mvp_compliance:comparison', args=[document.slug])}?{query}"
        )

        assert response.status_code == 404

    def test_a_number_of_another_document_answers_404(self, visitor):
        document = DocumentFactory()
        first = published(document, "First wording")
        published(document, "Second wording")
        other = DocumentFactory()
        for wording in ("One", "Two", "Three"):
            elsewhere = published(other, wording)

        response = visitor.get(comparison_address(document, first, elsewhere))

        assert response.status_code == 404

    def test_an_unknown_number_answers_404(self, visitor):
        document = DocumentFactory()
        first = published(document, "First wording")
        published(document, "Second wording")
        query = urlencode({"from": first.number, "to": "1999.1"})

        response = visitor.get(
            f"{reverse('mvp_compliance:comparison', args=[document.slug])}?{query}"
        )

        assert response.status_code == 404

    @pytest.mark.parametrize("missing", ["from", "to"])
    def test_a_missing_number_answers_404(self, visitor, missing):
        document = DocumentFactory()
        first = published(document, "First wording")
        second = published(document, "Second wording")
        query = {"from": first.number, "to": second.number}
        del query[missing]

        response = visitor.get(
            f"{reverse('mvp_compliance:comparison', args=[document.slug])}?"
            f"{urlencode(query)}"
        )

        assert response.status_code == 404

    def test_no_numbers_at_all_answers_404(self, visitor):
        document = DocumentFactory()
        published(document, "First wording")
        published(document, "Second wording")

        response = visitor.get(
            reverse("mvp_compliance:comparison", args=[document.slug])
        )

        assert response.status_code == 404

    def test_an_unknown_slug_answers_404(self, visitor):
        response = visitor.get(
            f"{reverse('mvp_compliance:comparison', args=['no-such-document'])}"
            "?from=2026.1&to=2026.2"
        )

        assert response.status_code == 404

    def test_a_document_with_only_drafts_answers_404(self, visitor):
        document = DocumentFactory()
        VersionFactory(document=document, markdown="One draft")
        VersionFactory(document=document, markdown="Another draft")

        response = visitor.get(
            f"{reverse('mvp_compliance:comparison', args=[document.slug])}"
            "?from=2026.1&to=2026.2"
        )

        assert response.status_code == 404

    def test_any_pair_on_a_document_with_one_published_version_answers_404(
        self, visitor
    ):
        document = DocumentFactory()
        only = published(document, "Only wording")

        response = visitor.get(comparison_address(document, only, only))

        assert response.status_code == 404

    def test_the_query_count_does_not_grow_with_the_versions(self, client):
        small = DocumentFactory()
        small_first = published(small, "Wording one")
        small_second = published(small, "Wording two")
        large = DocumentFactory()
        large_versions = [published(large, f"Wording {n}") for n in range(40)]

        def queries(document, older, newer):
            with CaptureQueriesContext(connection) as captured:
                response = client.get(comparison_address(document, older, newer))
            assert response.status_code == 200
            return len(captured)

        assert queries(large, large_versions[0], large_versions[-1]) == queries(
            small, small_first, small_second
        )


def comparison_href(document, older, newer):
    """A comparison link as the document's page writes it into its markup."""
    base = reverse("mvp_compliance:comparison", args=[document.slug])
    return f'href="{base}?from={older.number}&amp;to={newer.number}"'


@pytest.mark.django_db
class TestDocumentPageComparisons:
    """FS-005 US-2: the document's page offers a comparison of the version shown
    with each other published version, and a replaced version's alert offers one
    with the version in force."""

    def test_every_other_version_is_offered_from_the_one_shown(self, client):
        document = DocumentFactory()
        first = published(document, "First wording")
        second = published(document, "Second wording")
        third = published(document, "Third wording")

        content = client.get(version_address(document, second.number)).content.decode()

        assert comparison_href(document, second, first) in content
        assert comparison_href(document, second, third) in content
        assert comparison_href(document, second, second) not in content

    def test_the_page_of_the_version_in_force_offers_the_earlier_ones(self, client):
        document = DocumentFactory()
        first = published(document, "First wording")
        second = published(document, "Second wording")

        content = client.get(document_address(document)).content.decode()

        assert comparison_href(document, second, first) in content

    def test_a_document_with_one_version_offers_no_comparison(self, client):
        document = DocumentFactory()
        published(document)

        content = client.get(document_address(document)).content.decode()

        assert reverse("mvp_compliance:comparison", args=[document.slug]) not in content

    def test_a_draft_is_not_offered(self, client):
        document = DocumentFactory()
        published(document, "First wording")
        VersionFactory(document=document, markdown="Unpublished wording")

        content = client.get(document_address(document)).content.decode()

        assert reverse("mvp_compliance:comparison", args=[document.slug]) not in content

    def test_a_replaced_versions_alert_links_to_the_version_in_force(self, client):
        document = DocumentFactory()
        first = published(document, "First wording")
        published(document, "Second wording")
        current = published(document, "Third wording")

        content = client.get(version_address(document, first.number)).content.decode()

        alert = content[content.index('role="note"') : content.index('class="prose')]
        assert comparison_href(document, first, current) in alert

    def test_the_version_in_force_has_no_alert_to_carry_the_link(self, client):
        document = DocumentFactory()
        published(document, "First wording")
        published(document, "Second wording")

        content = client.get(document_address(document)).content.decode()

        assert 'role="note"' not in content

    def test_the_query_count_is_what_it_was_before_the_links(self, client):
        document = DocumentFactory()
        first = published(document, "First wording")
        published(document, "Second wording")

        with CaptureQueriesContext(connection) as captured:
            client.get(version_address(document, first.number))

        # The document, its versions, the version shown and the list of
        # documents, as the page cost before it linked anywhere. The version
        # shown is read once for the page, and the list loads no version.
        assert len(captured) == 4

    def test_the_query_count_does_not_grow_with_the_versions(self, client):
        small = DocumentFactory()
        small_first = published(small, "Wording one")
        published(small, "Wording two")
        large = DocumentFactory()
        large_first = published(large, "Wording zero")
        for number in range(1, 20):
            published(large, f"Wording {number}")

        def queries(document, first):
            with CaptureQueriesContext(connection) as captured:
                client.get(version_address(document, first.number))
            return len(captured)

        assert queries(large, large_first) == queries(small, small_first)


@pytest.mark.django_db
class TestDocumentList:
    """FS-004 US-4: every document page, with or without ``?version=``, lists
    every document that has a version in force beside the wording, the one shown
    marked active."""

    @staticmethod
    def side_list(client, address):
        content = client.get(address).content.decode()
        start = content.find('<nav id="document-list"')
        end = content.find("</nav>", start)
        return content[start:end] if start != -1 else ""

    @pytest.fixture
    def documents(self):
        terms = DocumentFactory(name="Terms of use")
        cookies = DocumentFactory(name="Cookie policy")
        privacy = DocumentFactory(name="Privacy policy")
        for document in (terms, cookies, privacy):
            published(document)
        return cookies, privacy, terms

    def test_every_document_in_force_is_listed_alphabetically_and_linked(
        self, client, documents
    ):
        cookies, privacy, terms = documents

        response = client.get(document_address(privacy))

        assert list(response.context["documents"]) == [cookies, privacy, terms]
        side_list = self.side_list(client, document_address(privacy))
        addresses = [f'href="{document_address(document)}"' for document in documents]
        positions = [side_list.index(address) for address in addresses]
        assert positions == sorted(positions)

    def test_a_version_address_lists_the_same_documents(self, client, documents):
        _cookies, privacy, _terms = documents
        earlier = privacy.versions.get()
        published(privacy, "Second wording")

        side_list = self.side_list(client, version_address(privacy, earlier.number))

        for document in documents:
            assert f'href="{document_address(document)}"' in side_list

    def test_the_document_shown_is_marked_active_and_no_other(self, client, documents):
        cookies, privacy, terms = documents

        side_list = self.side_list(client, document_address(privacy))

        assert (
            f'href="{document_address(privacy)}" class="menu-active" aria-current="page"'
            in side_list
        )
        assert side_list.count("menu-active") == 1
        assert side_list.count('aria-current="page"') == 1

    def test_the_document_shown_is_marked_active_with_a_version_parameter(
        self, client, documents
    ):
        _cookies, privacy, _terms = documents
        earlier = privacy.versions.get()
        published(privacy, "Second wording")

        side_list = self.side_list(client, version_address(privacy, earlier.number))

        assert (
            f'href="{document_address(privacy)}" class="menu-active" aria-current="page"'
            in side_list
        )
        assert side_list.count("menu-active") == 1

    def test_a_button_among_the_actions_opens_the_panel_holding_the_list(
        self, client, documents
    ):
        _cookies, privacy, _terms = documents

        content = client.get(document_address(privacy)).content.decode()

        toggle = re.search(
            r'class="[^"]*\bmvp-page-side-toggle\b[^"]*"\s+aria-controls="([^"]+)"',
            content,
        )
        assert toggle is not None
        panel = content.index(f'id="{toggle.group(1)}"')
        assert panel < content.index('<nav id="document-list"')

    def test_a_draft_only_document_and_an_empty_one_are_absent(self, client):
        shown = DocumentFactory(name="Privacy policy")
        published(shown)
        VersionFactory(document=DocumentFactory(name="Draft only"))
        DocumentFactory(name="Empty")

        response = client.get(document_address(shown))

        assert list(response.context["documents"]) == [shown]
        side_list = self.side_list(client, document_address(shown))
        assert "Draft only" not in side_list
        assert "Empty" not in side_list

    @pytest.mark.parametrize("with_version", [False, True], ids=["plain", "version"])
    def test_the_query_count_does_not_grow_with_the_documents_published(
        self, client, django_assert_num_queries, with_version
    ):
        shown = DocumentFactory(name="Document 0")
        version = published(shown)
        published(DocumentFactory(name="Document 1"))
        address = (
            version_address(shown, version.number)
            if with_version
            else document_address(shown)
        )
        client.get(address)  # warm caches
        with CaptureQueriesContext(connection) as small:
            client.get(address)
        for n in range(2, 6):
            published(DocumentFactory(name=f"Document {n}"))

        with django_assert_num_queries(len(small)):
            client.get(address)


@pytest.mark.django_db
class TestNotice:
    """A notice is published to be read: its page is the same as any document's, and
    says nothing about the reader having agreed to it."""

    @pytest.fixture
    def notice(self):
        return DocumentFactory(name="Impressum", kind=Document.Kind.NOTICE)

    def test_anonymous_and_signed_in_visitors_read_the_stored_html_number_and_date(
        self, client, notice
    ):
        version = published(notice, "Some **bold** wording")
        line = f"v{version.number} - " + date_format(
            timezone.localdate(version.published_at)
        )

        for signed_in in (False, True):
            if signed_in:
                client.force_login(UserFactory())
            response = client.get(document_address(notice))

            assert response.status_code == 200
            content = response.content.decode()
            assert version.html in content
            assert line in content

    def test_a_user_who_accepted_before_it_became_a_notice_sees_no_agreement_line(
        self, client
    ):
        document = DocumentFactory()
        first = published(document, "First wording")
        user = UserFactory()
        AcceptanceFactory(user=user, version=first)
        Document.objects.filter(pk=document.pk).update(kind=Document.Kind.NOTICE)
        second = published(document, "Second wording")
        client.force_login(user)

        for address in lead_addresses(document, first, second):
            assert "Agreed on" not in client.get(address).content.decode()

    def test_an_earlier_version_shows_its_own_html(self, client, notice):
        first = published(notice, "First wording")
        second = published(notice, "Second wording")

        content = client.get(version_address(notice, first.number)).content.decode()

        assert first.html in content
        assert second.html not in content

    def test_the_document_list_names_a_notice_and_an_agreed_document(
        self, client, notice
    ):
        published(notice)
        agreed = DocumentFactory()
        published(agreed)

        response = client.get(document_address(notice))

        assert set(response.context["documents"]) == {notice, agreed}
        content = response.content.decode()
        assert f'href="{document_address(notice)}"' in content
        assert f'href="{document_address(agreed)}"' in content

    def test_a_notice_with_only_a_draft_is_not_found(self, client, notice):
        VersionFactory(document=notice)

        assert client.get(document_address(notice)).status_code == 404


@pytest.mark.django_db
class TestBreadcrumbTrails:
    """Every page's trail is the document's name alone."""

    def test_the_trail_is_unchanged_by_the_version_parameter(self, client):
        document = DocumentFactory(name="Privacy policy")
        first = published(document, "First wording")
        published(document, "Second wording")

        response = client.get(version_address(document, first.number))

        assert response.context["page"]["breadcrumbs"] == [{"text": "Privacy policy"}]


@pytest.mark.django_db
class TestMountRoot:
    """There is no page listing every document: the mount's root is "not found"."""

    def test_the_mount_root_is_not_found(self, client):
        published(DocumentFactory())

        assert client.get("/legal/").status_code == 404


@pytest.mark.django_db
class TestTemplateOverride:
    """FS-014 US-1: a project restyles a page by placing a template at the same path."""

    def test_the_document_page_renders_the_project_template(
        self, client, project_templates
    ):
        document = DocumentFactory(name="Privacy policy")
        version = published(document)

        response = client.get(reverse("mvp_compliance:document", args=[document.slug]))

        content = response.content.decode()
        assert 'id="project-document-page"' in content
        assert "Privacy policy: project override" in content
        assert version.html in content
        assert "Earlier versions" not in content


@pytest.mark.django_db
class TestComparisonTemplate:
    """FS-005 US-3, FS-014 US-2: a project links to a comparison by its named route
    and restyles the page by placing a template at the same path."""

    def test_the_named_route_with_from_and_to_opens_the_comparison(self, client):
        document = DocumentFactory()
        older = published(document, "First wording")
        newer = published(document, "Second wording")
        address = reverse("mvp_compliance:comparison", args=[document.slug])

        response = client.get(address, {"from": older.number, "to": newer.number})

        assert response.status_code == 200
        assert response.context["comparison"].older == older
        assert response.context["comparison"].newer == newer

    def test_the_project_template_is_used_and_is_given_what_the_package_documents(
        self, client, project_templates
    ):
        document = DocumentFactory()
        older = published(document, "First wording")
        newer = published(document, "Second wording")

        response = client.get(comparison_address(document, older, newer))

        assert "project-comparison-page" in controls(response).ids
        assert response.context["document"] == document
        assert response.context["comparison"].newer == newer
        assert list(response.context["versions"]) == [newer, older]


@pytest.mark.django_db
class TestNoMenuEntry:
    """FS-004 US-6: the package adds nothing to a project's menus."""

    def test_serving_every_page_leaves_the_app_menu_unchanged(self, client):
        before = [child.name for child in AppMenu.children]
        document = DocumentFactory()
        version = published(document)

        for address in [
            reverse("mvp_compliance:document", args=[document.slug]),
            version_address(document, version.number),
        ]:
            client.get(address)

        assert [child.name for child in AppMenu.children] == before

    def test_the_package_does_not_touch_the_menu_library(self):
        package = Path(mvp_compliance.__file__).parent

        offenders = [
            path.name
            for path in package.rglob("*.py")
            if "AppMenu" in path.read_text(encoding="utf-8")
            or "MobileFooterMenu" in path.read_text(encoding="utf-8")
        ]

        assert offenders == []


#: FS-004 US-1, US-6: no page says the site is compliant or names a regulation.
FORBIDDEN_WORDS = ("compliant", "compliance", "gdpr")

TEMPLATES = Path(mvp_compliance.__file__).parent / "templates"
#: The package's page templates, and the components those pages are built from.
PAGE_TEMPLATES = sorted(
    [
        *(TEMPLATES / "mvp_compliance").glob("*.html"),
        *(TEMPLATES / "mvp_compliance" / "copy").glob("*.html"),
        *(TEMPLATES / "cotton" / "compliance").glob("*.html"),
    ],
    key=lambda path: path.name,
)
TRANSLATE_TAG = re.compile(r'{%\s*(?:translate|trans)\s+"([^"]*)"')
BLOCKTRANSLATE_TAG = re.compile(
    r"{%\s*(?:blocktranslate|blocktrans)\b[^%]*%}(.*?){%\s*(?:endblocktranslate|endblocktrans)\s*%}",
    re.DOTALL,
)
PLURAL_TAG = re.compile(r"{%\s*plural\s*%}")
VARIABLE = re.compile(r"{{\s*(\w+)[^}]*}}")


def template_msgids(path):
    """Every msgid a page template asks for, as ``makemessages`` would write it."""
    source = path.read_text(encoding="utf-8")
    msgids = set(TRANSLATE_TAG.findall(source))
    for body in BLOCKTRANSLATE_TAG.findall(source):
        # A plural block holds two strings, which the catalog lists apart.
        for part in PLURAL_TAG.split(body):
            msgids.add(VARIABLE.sub(r"%(\1)s", part.strip()))
    return msgids


class TestPageStrings:
    """FS-004 US-2, US-6: every string the pages show is translatable, and none
    claims compliance."""

    def test_the_page_template_is_the_document_page(self):
        assert [path.name for path in PAGE_TEMPLATES] == [
            "_agreed_version_rows.html",
            "account_deleted.html",
            "agreed_documents.html",
            "agreement.html",
            "comparison.html",
            "copy_value.html",
            "delete_account.html",
            "document_detail.html",
            "documents.html",
            "index.html",
            "outstanding.html",
            "personal_data.html",
            "translation_notice.html",
        ]

    @pytest.mark.parametrize("path", PAGE_TEMPLATES, ids=lambda path: path.name)
    def test_every_string_in_a_page_template_is_in_the_english_catalog(self, path):
        msgids = template_msgids(path)
        # catalog_entries() reads the file as written, so a quote is still escaped.
        catalog = {
            msgid.replace('\\"', '"') for msgid, _msgstr in catalog_entries() if msgid
        }

        assert msgids <= catalog

    def test_at_least_one_page_carries_a_translatable_string(self):
        assert any(template_msgids(path) for path in PAGE_TEMPLATES)

    @pytest.mark.django_db
    def test_the_replaced_message_renders_in_german(self, client):
        document = DocumentFactory()
        first = published(document, "First wording")
        published(document, "Second wording")
        address = version_address(document, first.number)

        with translation.override("de"):
            content = client.get(address).content.decode()

        assert "wurde ersetzt" in content
        assert "has been replaced" not in content

    @pytest.mark.parametrize("path", PAGE_TEMPLATES, ids=lambda path: path.name)
    def test_no_page_string_claims_compliance_or_names_a_regulation(self, path):
        for msgid in template_msgids(path):
            lowered = msgid.lower()
            for word in FORBIDDEN_WORDS:
                assert word not in lowered, msgid

    ADMIN_AND_EMAIL_TEMPLATES = sorted(
        [
            *(TEMPLATES / "admin" / "mvp_compliance").rglob("*.html"),
            *(TEMPLATES / "mvp_compliance" / "email").glob("*"),
        ],
        key=str,
    )

    @pytest.mark.parametrize(
        "path", ADMIN_AND_EMAIL_TEMPLATES, ids=lambda path: path.name
    )
    def test_no_admin_or_email_template_claims_compliance_or_names_a_regulation(
        self, path
    ):
        for msgid in template_msgids(path):
            lowered = msgid.lower()
            for word in FORBIDDEN_WORDS:
                assert word not in lowered, (path.name, msgid)

    def test_no_string_the_package_translates_claims_compliance(self):
        # The package's own name, and the names of its settings, are not claims.
        named = ("MVP_COMPLIANCE_",)
        strings = python_translatable_strings() | template_translatable_strings()

        offending = [
            text
            for text in strings
            if text != "Compliance"
            and not any(name in text for name in named)
            and any(word in text.lower() for word in FORBIDDEN_WORDS)
        ]

        assert offending == []

    @pytest.mark.django_db
    def test_no_rendered_page_claims_compliance_or_names_a_regulation(self, client):
        current = DocumentFactory(name="Privacy policy")
        published(current, "First wording")
        replaced = published(current, "Second wording")
        earlier = current.versions.exclude(pk=replaced.pk).get()
        addresses = [
            reverse("mvp_compliance:document", args=[current.slug]),
            version_address(current, replaced.number),
            version_address(current, earlier.number),
        ]

        for address in addresses:
            text = re.sub(r"<[^>]+>", " ", client.get(address).content.decode())
            lowered = text.lower()
            for word in FORBIDDEN_WORDS:
                assert word not in lowered, (address, word)


def agreed_address():
    return reverse("mvp_compliance:agreed")


@pytest.mark.django_db
class TestAgreedDocumentsStrings:
    """FS-009 US-1: the list as rendered, title, trail and menu entry included,
    claims nothing."""

    def test_the_rendered_list_claims_no_compliance_and_names_no_regulation(
        self, client
    ):
        user = UserFactory()
        document = DocumentFactory(name="Privacy policy")
        Acceptance.objects.record(user, published(document, "First wording"))
        published(document, "Second wording")
        client.force_login(user)

        content = client.get(agreed_address()).content.decode()

        lowered = re.sub(r"<[^>]+>", " ", content).lower()
        for word in FORBIDDEN_WORDS:
            assert word not in lowered, word


def accept(user, document, count=1):
    """Publish ``count`` new versions of ``document``, accepted by ``user``, oldest first."""
    accepted = []
    for _ in range(count):
        wording = f"Wording {document.versions.count() + 1}"
        accepted.append(Acceptance.objects.record(user, published(document, wording)))
    return accepted


@pytest.mark.django_db
class TestAgreedDocuments:
    """FS-009 US-1, US-4: a signed-in person's own list of what they agreed to."""

    @staticmethod
    def listed(response):
        """What the page lists: ``[(document, [version, ...], [earlier version, ...])]``."""
        return [
            (
                entry["document"],
                [acceptance.version for acceptance in entry["shown"]],
                [acceptance.version for acceptance in entry["earlier"]],
            )
            for entry in response.context["entries"]
        ]

    def test_one_accepted_version_is_listed_with_its_number_and_the_day_it_was_accepted(
        self, signed_in, user
    ):
        document = DocumentFactory()
        (acceptance,) = accept(user, document)

        response = signed_in.get(agreed_address())

        assert response.status_code == 200
        assert self.listed(response) == [(document, [acceptance.version], [])]
        content = response.content.decode()
        assert version_address(document, acceptance.version.number) in content
        assert date_format(timezone.localdate(acceptance.accepted_at)) in content

    def test_versions_of_one_document_are_under_one_entry_newest_published_first(
        self, signed_in, user
    ):
        document = DocumentFactory()
        first, second, third = accept(user, document, 3)

        response = signed_in.get(agreed_address())

        assert self.listed(response) == [
            (document, [third.version, second.version, first.version], [])
        ]

    def test_documents_are_listed_by_name(self, signed_in, user):
        beta = DocumentFactory(name="Beta terms")
        alpha = DocumentFactory(name="Alpha terms")
        accept(user, beta)
        accept(user, alpha)

        response = signed_in.get(agreed_address())

        assert [document for document, _, _ in self.listed(response)] == [alpha, beta]

    def test_every_listed_version_links_to_its_own_page_current_and_superseded_alike(
        self, signed_in, user
    ):
        document = DocumentFactory()
        superseded, current = accept(user, document, 2)

        superseded.version.refresh_from_db()
        content = signed_in.get(agreed_address()).content.decode()

        assert superseded.version.status == superseded.version.Status.SUPERSEDED
        assert current.version.status == current.version.Status.CURRENT
        for acceptance in (superseded, current):
            address = version_address(document, acceptance.version.number)
            assert address in content

    def test_following_a_link_serves_that_versions_stored_html(self, signed_in, user):
        document = DocumentFactory()
        superseded, _current = accept(user, document, 2)

        page = signed_in.get(version_address(document, superseded.version.number))

        assert page.status_code == 200
        assert superseded.version.html in page.content.decode()

    def test_each_person_sees_only_their_own_acceptances(self, client, user):
        other = UserFactory()
        document = DocumentFactory()
        mine, theirs = accept(user, document)[0], accept(other, document)[0]

        client.force_login(user)
        mine_listed = self.listed(client.get(agreed_address()))
        client.force_login(other)
        theirs_listed = self.listed(client.get(agreed_address()))

        assert mine_listed == [(document, [mine.version], [])]
        assert theirs_listed == [(document, [theirs.version], [])]

    def test_a_staff_member_sees_only_their_own_acceptances(self, client):
        staff = UserFactory(is_staff=True, is_superuser=True)
        accept(UserFactory(), DocumentFactory())
        client.force_login(staff)

        response = client.get(agreed_address())

        assert response.status_code == 200
        assert list(response.context["entries"]) == []

    @pytest.mark.parametrize("appended", ["x/", "1/", "x/y/"])
    def test_an_address_with_anything_appended_is_not_found(self, signed_in, appended):
        response = signed_in.get(agreed_address() + appended)

        assert response.status_code == 404

    def test_nothing_in_the_query_string_names_another_person(self, client, user):
        other = UserFactory()
        accept(other, DocumentFactory())
        client.force_login(user)

        response = client.get(
            agreed_address(),
            {"user": other.pk, "subject": other.pk, "person": other.pk},
        )

        assert list(response.context["entries"]) == []

    def test_a_person_with_no_acceptances_gets_the_page_with_no_entries(
        self, signed_in
    ):
        response = signed_in.get(agreed_address())

        assert response.status_code == 200
        assert list(response.context["entries"]) == []

    def test_an_anonymous_visitor_is_sent_to_sign_in_and_sees_no_record(
        self, client, user
    ):
        document = DocumentFactory(name="Visible only to its acceptor")
        accept(user, document)

        response = client.get(agreed_address())

        assert response.status_code == 302
        assert response["Location"].startswith(reverse("account_login"))
        assert document.name not in response.content.decode()

    def test_a_document_made_a_notice_is_not_listed(self, signed_in, user):
        document = DocumentFactory()
        accept(user, document)
        Document.objects.filter(pk=document.pk).update(kind=Document.Kind.NOTICE)

        response = signed_in.get(agreed_address())

        assert list(response.context["entries"]) == []

    def test_a_document_the_person_never_accepted_is_not_listed(self, signed_in, user):
        accepted = DocumentFactory()
        accept(user, accepted)
        published(DocumentFactory())

        response = signed_in.get(agreed_address())

        assert [document for document, _, _ in self.listed(response)] == [accepted]

    def test_a_renamed_document_is_shown_under_its_present_name(self, signed_in, user):
        document = DocumentFactory(name="Old name")
        accept(user, document)
        document.name = "Present name"
        document.save()

        response = signed_in.get(agreed_address())

        assert [entry["document"].name for entry in response.context["entries"]] == [
            "Present name"
        ]
        assert "Present name" in response.content.decode()
        assert "Old name" not in response.content.decode()

    def test_markup_in_a_document_name_is_escaped(self, signed_in, user):
        document = DocumentFactory(name="<script>alert(1)</script>")
        accept(user, document)

        content = signed_in.get(agreed_address()).content.decode()

        assert "<script>alert(1)</script>" not in content
        assert "&lt;script&gt;alert(1)&lt;/script&gt;" in content

    def test_more_than_four_accepted_versions_show_the_newest_three_and_fold_the_rest(
        self, signed_in, user
    ):
        document = DocumentFactory()
        accepted = accept(user, document, 5)
        newest_first = [acceptance.version for acceptance in reversed(accepted)]

        response = signed_in.get(agreed_address())

        assert self.listed(response) == [(document, newest_first[:3], newest_first[3:])]
        content = response.content.decode()
        for version in newest_first:
            assert version_address(document, version.number) in content

    def test_four_accepted_versions_are_all_shown_and_none_folded(
        self, signed_in, user
    ):
        document = DocumentFactory()
        accepted = accept(user, document, 4)
        newest_first = [acceptance.version for acceptance in reversed(accepted)]

        response = signed_in.get(agreed_address())

        assert self.listed(response) == [(document, newest_first, [])]

    def test_the_query_count_does_not_grow_with_the_acceptances_held(
        self, client, django_assert_num_queries
    ):
        one, many = UserFactory(), UserFactory()
        accept(one, DocumentFactory())
        for _ in range(10):
            accept(many, DocumentFactory(), 5)
        client.force_login(one)
        client.get(agreed_address())  # warm caches

        with CaptureQueriesContext(connection) as single:
            client.get(agreed_address())
        client.force_login(many)
        with django_assert_num_queries(len(single)):
            client.get(agreed_address())

    def test_opening_the_page_writes_nothing(self, signed_in, user):
        accept(user, DocumentFactory(), 2)
        counts = lambda: [
            model.objects.count()
            for model in (Acceptance, Disclosure, Version, Document)
        ]
        before = counts()

        signed_in.get(agreed_address())

        assert counts() == before

    def test_posting_to_the_page_is_refused(self, signed_in, user):
        accept(user, DocumentFactory())
        before = Acceptance.objects.count()

        response = signed_in.post(agreed_address())

        assert response.status_code == 405
        assert Acceptance.objects.count() == before

    def test_a_document_created_under_the_lists_slug_does_not_take_its_address(
        self, signed_in, user
    ):
        reserved = Document.objects.create(name="Agreed", slug="agreed")
        published(reserved)
        (acceptance,) = accept(user, DocumentFactory())

        response = signed_in.get(agreed_address())

        assert response.status_code == 200
        assert self.listed(response) == [
            (acceptance.version.document, [acceptance.version], [])
        ]


@pytest.mark.django_db
class TestNewerVersionInForce:
    """FS-009 US-2: a listed document whose version in force the person has not
    accepted carries that version."""

    @staticmethod
    def newer(response):
        """What the page carries as ``newer``: ``{document: version in force or None}``."""
        return {
            entry["document"]: entry["newer"] for entry in response.context["entries"]
        }

    def test_a_superseded_latest_acceptance_gets_the_version_in_force_and_its_plain_address(
        self, signed_in, user
    ):
        document = DocumentFactory()
        accept(user, document)
        in_force = published(document, "Newer wording")

        response = signed_in.get(agreed_address())

        assert self.newer(response) == {document: in_force}
        content = response.content.decode()
        assert f'href="{document_address(document)}"' in content
        assert f"{document_address(document)}?version={in_force.number}" not in content

    def test_a_person_who_accepted_the_version_in_force_gets_none(
        self, signed_in, user
    ):
        document = DocumentFactory()
        accept(user, document)

        response = signed_in.get(agreed_address())

        assert self.newer(response) == {document: None}

    def test_earlier_acceptances_do_not_change_that_the_version_in_force_was_accepted(
        self, signed_in, user
    ):
        document = DocumentFactory()
        accept(user, document, 3)

        response = signed_in.get(agreed_address())

        assert self.newer(response) == {document: None}

    def test_each_document_is_judged_on_its_own_versions(self, signed_in, user):
        behind = DocumentFactory(name="Behind terms")
        level = DocumentFactory(name="Level terms")
        accept(user, behind, 2)
        accept(user, level, 2)
        in_force = published(behind)

        response = signed_in.get(agreed_address())

        assert self.newer(response) == {behind: in_force, level: None}

    def test_another_persons_acceptance_of_the_version_in_force_does_not_count(
        self, signed_in, user
    ):
        document = DocumentFactory()
        accept(user, document)
        in_force = published(document)
        Acceptance.objects.record(UserFactory(), in_force)

        response = signed_in.get(agreed_address())

        assert self.newer(response) == {document: in_force}

    def test_the_page_holds_no_form(self, signed_in, user):
        document = DocumentFactory()
        accept(user, document)
        published(document)

        response = signed_in.get(agreed_address())

        content = response.content.decode()
        listing = content[content.index('id="agreed-documents"') :]
        assert "<form" not in listing

    def test_a_version_published_between_two_requests_shows_on_the_second(
        self, signed_in, user
    ):
        document = DocumentFactory()
        accept(user, document)
        assert self.newer(signed_in.get(agreed_address())) == {document: None}

        in_force = published(document)

        assert self.newer(signed_in.get(agreed_address())) == {document: in_force}

    def test_the_query_count_does_not_grow_with_the_acceptances_held(
        self, client, django_assert_num_queries
    ):
        one, many = UserFactory(), UserFactory()
        behind = DocumentFactory()
        accept(one, behind)
        published(behind)
        for index in range(10):
            document = DocumentFactory()
            accept(many, document, 5)
            if index == 0:
                published(document)
        client.force_login(one)
        client.get(agreed_address())  # warm caches

        with CaptureQueriesContext(connection) as single:
            client.get(agreed_address())
        client.force_login(many)
        with django_assert_num_queries(len(single)):
            client.get(agreed_address())


@pytest.mark.django_db
class TestAgreedDocumentsComparison:
    """FS-009 US-2: a document whose newest accepted version is not in force
    links to the comparison of that version with the one in force."""

    def test_a_document_behind_the_version_in_force_links_to_the_comparison(
        self, signed_in, user
    ):
        document = DocumentFactory()
        (accepted,) = accept(user, document)
        in_force = published(document, "Newer wording")

        content = signed_in.get(agreed_address()).content.decode()

        assert comparison_href(document, accepted.version, in_force) in content

    def test_a_document_accepted_at_the_version_in_force_has_no_link(
        self, signed_in, user
    ):
        document = DocumentFactory()
        accept(user, document, 2)

        content = signed_in.get(agreed_address()).content.decode()

        assert reverse("mvp_compliance:comparison", args=[document.slug]) not in content

    def test_the_link_compares_the_newest_accepted_version_with_the_one_in_force(
        self, signed_in, user
    ):
        document = DocumentFactory()
        first, second = (acceptance.version for acceptance in accept(user, document, 2))
        published(document, "Third wording")
        in_force = published(document, "Fourth wording")

        content = signed_in.get(agreed_address()).content.decode()

        assert comparison_href(document, second, in_force) in content
        assert comparison_href(document, first, in_force) not in content

    def test_the_newest_accepted_is_the_latest_published_not_the_latest_agreed_to(
        self, signed_in, user
    ):
        document = DocumentFactory()
        first, second, third = (published(document, f"Wording {n}") for n in "123")
        in_force = published(document, "Wording 4")
        Acceptance.objects.record(user, third)
        Acceptance.objects.record(user, first)

        content = signed_in.get(agreed_address()).content.decode()

        assert comparison_href(document, third, in_force) in content
        assert comparison_href(document, first, in_force) not in content
        assert comparison_href(document, second, in_force) not in content

    def test_each_document_is_linked_from_its_own_newest_accepted_version(
        self, signed_in, user
    ):
        behind = DocumentFactory(name="Behind terms")
        level = DocumentFactory(name="Level terms")
        (accepted,) = accept(user, behind)
        accept(user, level)
        in_force = published(behind)

        content = signed_in.get(agreed_address()).content.decode()

        assert comparison_href(behind, accepted.version, in_force) in content
        assert reverse("mvp_compliance:comparison", args=[level.slug]) not in content

    def test_the_query_count_is_the_same_for_one_document_and_for_five(
        self, client, django_assert_num_queries
    ):
        one, five = UserFactory(), UserFactory()
        single = DocumentFactory()
        accept(one, single)
        published(single)
        for _ in range(5):
            document = DocumentFactory()
            accept(five, document, 2)
            published(document)
        client.force_login(one)
        client.get(agreed_address())  # warm caches

        with CaptureQueriesContext(connection) as counted:
            client.get(agreed_address())
        client.force_login(five)
        with django_assert_num_queries(len(counted)):
            client.get(agreed_address())


@pytest.mark.django_db
@pytest.mark.urls("tests.urls_package_only")
class TestWithoutTheAccountArea:
    """FS-009 US-4: a project that mounts only the package's pages
    has no list, and its document pages keep working."""

    def test_the_system_checks_pass(self):
        call_command("check")

    def test_a_document_page_answers_and_holds_no_link_to_the_list(self, client):
        document = DocumentFactory()
        published(document)

        response = client.get(document_address(document))

        assert response.status_code == 200
        assert agreed_address() not in response.content.decode()

    def test_the_lists_address_is_not_found_for_a_signed_in_person(self, client, user):
        client.force_login(user)

        assert client.get(agreed_address()).status_code == 404

    def test_the_lists_address_is_not_found_for_an_anonymous_visitor(self, client):
        response = client.get(agreed_address())

        assert response.status_code == 404


class FormControls(HTMLParser):
    """Collects the attributes of every ``<input>`` and ``<form>`` in a page."""

    def __init__(self):
        super().__init__()
        self.inputs = []
        self.forms = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if "id" in attributes:
            self.ids.add(attributes["id"])
        if tag == "input":
            self.inputs.append(attributes)
        elif tag == "form":
            self.forms.append(attributes)


def controls(response):
    """The page's inputs, forms and ids, parsed from the rendered response."""
    parser = FormControls()
    parser.feed(response.content.decode())
    return parser


@pytest.mark.django_db
class TestAgreement:
    """FS-008 US-1: a signed-in person agrees to what is outstanding and carries on."""

    @staticmethod
    def submission(*versions, destination="/dashboard/"):
        """A submission that lists and agrees to ``versions``."""
        ids = [version.pk for version in versions]
        return {"agree": ids, "listed": ids, "next": destination}

    def test_one_outstanding_document_is_listed_with_its_version_in_force(
        self, signed_in
    ):
        document = DocumentFactory()
        version = published(document)

        response = signed_in.get(agreement_address())

        assert response.status_code == 200
        (entry,) = response.context["entries"]
        assert entry["document"] == document
        assert entry["version"] == version

    def test_the_page_links_to_the_page_of_that_version(self, signed_in):
        document = DocumentFactory()
        first = published(document, "First wording")
        second = published(document, "Second wording")

        response = signed_in.get(agreement_address())

        content = response.content.decode()
        assert version_address(document, second.number) in content
        assert version_address(document, first.number) not in content

    def test_the_page_holds_none_of_the_versions_stored_html(self, signed_in):
        version = published(DocumentFactory(), "A clause with **emphasis** in it")

        response = signed_in.get(agreement_address())

        assert version.html
        assert version.html not in response.content.decode()

    def test_agreeing_records_one_acceptance_and_goes_on_to_the_destination(
        self, signed_in, user
    ):
        version = published(DocumentFactory())

        response = signed_in.post(
            agreement_address(),
            self.submission(version, destination="/dashboard/?tab=2"),
        )

        assert response.status_code == 302
        assert response["Location"] == "/dashboard/?tab=2"
        acceptance = Acceptance.objects.get()
        assert acceptance.version == version
        assert acceptance.subject == Acceptance.subject_of(user)

    def test_opening_the_page_records_nothing(self, signed_in):
        published(DocumentFactory())

        signed_in.get(agreement_address("/dashboard/"))

        assert not Acceptance.objects.exists()

    def test_a_submission_agreeing_to_nothing_records_nothing_and_says_so(
        self, signed_in
    ):
        version = published(DocumentFactory())

        response = signed_in.post(
            agreement_address(), {"listed": [version.pk], "next": "/dashboard/"}
        )

        assert response.status_code == 200
        assert response.context["missing"]
        assert not Acceptance.objects.exists()

    def test_a_visitor_who_is_not_signed_in_is_sent_to_sign_in_and_back(self, client):
        published(DocumentFactory())
        address = agreement_address("/dashboard/")

        response = client.get(address)

        assert response.status_code == 302
        sign_in = urlsplit(response["Location"])
        assert sign_in.path == reverse("account_login")
        assert parse_qs(sign_in.query)["next"] == [address]

    def test_an_earlier_version_accepted_leaves_the_version_in_force_outstanding(
        self, signed_in, user
    ):
        document = DocumentFactory()
        earlier = Acceptance.objects.record(user, published(document, "First"))
        second = published(document, "Second")

        listed = signed_in.get(agreement_address()).context["entries"]
        signed_in.post(agreement_address(), self.submission(second))

        assert [entry["version"] for entry in listed] == [second]
        assert Acceptance.objects.for_person(user).count() == 2
        assert Acceptance.objects.get(pk=earlier.pk).version == earlier.version

    def test_a_notice_and_a_document_with_only_a_draft_are_not_listed(self, signed_in):
        notice = DocumentFactory(kind=Document.Kind.NOTICE)
        published(notice)
        VersionFactory(document=DocumentFactory())
        # One outstanding document, so the page is drawn and not passed over.
        outstanding = DocumentFactory()
        published(outstanding)

        response = signed_in.get(agreement_address())

        listed = [entry["document"] for entry in response.context["entries"]]
        assert listed == [outstanding]

    def test_the_same_agreement_submitted_twice_leaves_one_acceptance(self, signed_in):
        version = published(DocumentFactory())
        submission = self.submission(version)

        first = signed_in.post(agreement_address(), submission)
        second = signed_in.post(agreement_address(), submission)

        assert first["Location"] == second["Location"] == "/dashboard/"
        assert Acceptance.objects.filter(version=version).count() == 1

    def test_a_submission_naming_a_version_that_was_not_listed_records_nothing(
        self, signed_in, user
    ):
        listed = published(DocumentFactory())
        document = DocumentFactory()
        superseded = published(document, "First")
        published(document, "Second")
        superseded.refresh_from_db()
        draft = VersionFactory(document=DocumentFactory())
        accepted = published(DocumentFactory())
        Acceptance.objects.record(user, accepted)
        notice = DocumentFactory(kind=Document.Kind.NOTICE)
        in_notice = published(notice)
        ids = [superseded.pk, draft.pk, accepted.pk, in_notice.pk, "not-a-number"]

        response = signed_in.post(
            agreement_address(), {"agree": ids, "listed": [listed.pk]}
        )

        assert response.status_code == 200
        assert list(Acceptance.objects.values_list("version", flat=True)) == [
            accepted.pk
        ]

    def test_a_submission_without_the_token_is_refused_and_records_nothing(self, user):
        version = published(DocumentFactory())
        client = Client(enforce_csrf_checks=True)
        client.force_login(user)

        response = client.post(agreement_address(), self.submission(version))

        assert response.status_code == 403
        assert not Acceptance.objects.exists()

    def test_the_refusal_holds_in_a_project_running_no_csrf_middleware(
        self, user, settings
    ):
        settings.MIDDLEWARE = [
            name for name in settings.MIDDLEWARE if "csrf" not in name.lower()
        ]
        version = published(DocumentFactory())
        client = Client(enforce_csrf_checks=True)
        client.force_login(user)

        response = client.post(agreement_address(), self.submission(version))

        assert response.status_code == 403
        assert not Acceptance.objects.exists()

    def test_the_connecting_address_is_held_when_the_project_keeps_it(self, signed_in):
        version = published(DocumentFactory())

        with override_settings(MVP_COMPLIANCE_RECORD_IP_ADDRESS=True):
            signed_in.post(
                agreement_address(),
                self.submission(version),
                REMOTE_ADDR="203.0.113.5",
            )

        assert Acceptance.objects.get().ip_address == "203.0.113.5"

    def test_no_address_is_held_by_default(self, signed_in):
        version = published(DocumentFactory())

        signed_in.post(
            agreement_address(), self.submission(version), REMOTE_ADDR="203.0.113.5"
        )

        assert Acceptance.objects.get().ip_address is None

    def test_a_document_name_containing_markup_is_escaped(self, signed_in):
        published(DocumentFactory(name="<script>alert(1)</script>"))

        content = signed_in.get(agreement_address()).content.decode()

        assert "<script>alert(1)" not in content
        assert "&lt;script&gt;alert(1)&lt;/script&gt;" in content

    @pytest.mark.parametrize(
        "destination",
        [
            "https://elsewhere.example/dashboard/",
            "http://elsewhere.example/dashboard/",
            "//elsewhere.example/dashboard/",
            "javascript:alert(1)",
        ],
    )
    def test_a_destination_off_this_site_is_replaced_by_the_default(
        self, signed_in, destination
    ):
        version = published(DocumentFactory())

        shown = signed_in.get(agreement_address(destination))
        sent = signed_in.post(
            agreement_address(), self.submission(version, destination=destination)
        )

        assert shown.context["destination"] == "/"
        assert sent["Location"] == "/"

    def test_a_required_toggle_is_marked_required_and_not_yet_invalid(self, signed_in):
        published(DocumentFactory())
        published(DocumentFactory())

        response = signed_in.get(agreement_address())

        toggles = [f for f in controls(response).inputs if f.get("name") == "agree"]
        assert len(toggles) == 2
        for toggle in toggles:
            assert "data-required" in toggle
            assert toggle["aria-required"] == "true"
            assert "aria-invalid" not in toggle
            assert "aria-describedby" not in toggle

    def test_each_toggle_is_named_for_its_document(self, signed_in):
        published(DocumentFactory(name="Terms of use"))

        content = signed_in.get(agreement_address()).content.decode()

        assert 'I agree<span class="sr-only"> to Terms of use</span>' in content

    def test_a_required_toggle_left_off_is_marked_invalid_and_points_at_the_message(
        self, signed_in
    ):
        agreed = published(DocumentFactory())
        left_off = published(DocumentFactory())
        listed = [agreed.pk, left_off.pk]

        response = signed_in.post(
            agreement_address(), {"agree": [agreed.pk], "listed": listed}
        )

        assert response.context["missing"]
        page = controls(response)
        assert "agreement-missing" in page.ids
        (toggle,) = [f for f in page.inputs if f.get("name") == "agree"]
        assert toggle["value"] == str(left_off.pk)
        assert toggle["aria-invalid"] == "true"
        assert toggle["aria-describedby"] == "agreement-missing"

    def test_a_document_created_under_the_slug_agree_does_not_take_the_address(
        self, signed_in
    ):
        document = DocumentFactory(slug="agree")
        published(document)

        response = signed_in.get(agreement_address())

        assert response.status_code == 200
        assert response.templates[0].name == "mvp_compliance/agreement.html"
        (entry,) = response.context["entries"]
        assert entry["document"] == document


@pytest.mark.django_db
class TestAgreementNotRecorded:
    """FS-008 US-2: a submission whose acceptances could not be stored is asked
    again."""

    @staticmethod
    def submission(*versions, destination="/dashboard/"):
        """A submission that lists and agrees to ``versions``."""
        ids = [version.pk for version in versions]
        return {"agree": ids, "listed": ids, "next": destination}

    @staticmethod
    def failing(error):
        """Make the write of the page's acceptances raise ``error``."""
        return patch.object(AgreementView, "record_agreed", side_effect=error)

    @pytest.mark.parametrize("error", [DatabaseError, RecordError])
    def test_a_failed_write_shows_the_page_again_and_records_nothing(
        self, signed_in, user, error
    ):
        document = DocumentFactory()
        version = published(document)

        with self.failing(error("the write failed")):
            response = signed_in.post(agreement_address(), self.submission(version))

        assert response.status_code == 200
        assert response.context["failed"]
        assert not Acceptance.objects.exists()
        assert list(Document.objects.outstanding_for(user)) == [document]

    def test_the_toggles_that_were_on_come_back_on(self, signed_in):
        agreed = published(DocumentFactory())
        left_off = published(DocumentFactory())

        with self.failing(DatabaseError("the write failed")):
            response = signed_in.post(
                agreement_address(),
                {
                    "agree": [agreed.pk],
                    "listed": [agreed.pk, left_off.pk],
                    "next": "/dashboard/",
                },
            )

        toggles = {
            field["value"]: field
            for field in controls(response).inputs
            if field.get("name") == "agree"
        }
        assert "checked" in toggles[str(agreed.pk)]
        assert "checked" not in toggles[str(left_off.pk)]

    def test_submitting_again_once_the_write_works_goes_on_to_the_destination(
        self, signed_in
    ):
        version = published(DocumentFactory())
        submission = self.submission(version, destination="/dashboard/?tab=2")

        with self.failing(DatabaseError("the write failed")):
            signed_in.post(agreement_address(), submission)
        response = signed_in.post(agreement_address(), submission)

        assert response.status_code == 302
        assert response["Location"] == "/dashboard/?tab=2"
        assert Acceptance.objects.get().version == version

    @pytest.mark.parametrize("error", [DatabaseError, RecordError])
    def test_the_failure_is_logged_with_its_cause_and_kept_from_the_page(
        self, signed_in, caplog, error
    ):
        version = published(DocumentFactory())
        cause = error("secret cause of the failure")

        with (
            caplog.at_level(logging.ERROR, logger="mvp_compliance.views"),
            self.failing(cause),
        ):
            response = signed_in.post(agreement_address(), self.submission(version))

        (record,) = [
            record for record in caplog.records if record.name == "mvp_compliance.views"
        ]
        assert record.levelno == logging.ERROR
        assert record.exc_info[1] is cause
        assert "secret cause of the failure" not in response.content.decode()

    def test_a_write_that_stores_nothing_and_raises_nothing_does_not_let_through(
        self, signed_in
    ):
        version = published(DocumentFactory())

        with patch.object(AgreementView, "record_agreed", return_value=None):
            response = signed_in.post(agreement_address(), self.submission(version))

        assert response.status_code == 200
        assert not Acceptance.objects.exists()

    def test_a_failure_after_some_acceptances_were_written_keeps_none_of_them(
        self, signed_in
    ):
        versions = [published(DocumentFactory()) for _ in range(3)]

        def write_all_then_fail(view, versions):
            Acceptance.objects.record_many(view.request.user, versions)
            raise DatabaseError("the third write failed")

        with patch.object(AgreementView, "record_agreed", write_all_then_fail):
            response = signed_in.post(agreement_address(), self.submission(*versions))

        assert response.status_code == 200
        assert not Acceptance.objects.exists()


@pytest.mark.django_db
class TestSeveralOutstanding:
    """FS-008 US-3, US-4, US-11: several outstanding documents agreed to in one
    sitting."""

    @staticmethod
    def submission(listed, agreed=None, destination="/dashboard/"):
        """A submission listing ``listed`` and agreeing to ``agreed`` (default: all)."""
        agreed = listed if agreed is None else agreed
        return {
            "agree": [version.pk for version in agreed],
            "listed": [version.pk for version in listed],
            "next": destination,
        }

    @staticmethod
    def toggles(response):
        """The page's agree toggles, by the version id they carry."""
        return {
            field["value"]: field
            for field in controls(response).inputs
            if field.get("name") == "agree"
        }

    @pytest.fixture
    def optional(self, monkeypatch):
        """Make ``is_optional`` answer true for the documents put in the set."""
        chosen = set()
        monkeypatch.setattr(
            AgreementView, "is_optional", lambda view, document: document.pk in chosen
        )
        return chosen

    def test_each_entry_links_to_its_own_current_version(self, signed_in):
        documents = [DocumentFactory() for _ in range(3)]
        replaced = []
        current = []
        for document in documents:
            replaced.append(published(document, "First"))
            current.append(published(document, "Second"))

        response = signed_in.get(agreement_address())

        entries = response.context["entries"]
        assert [entry["document"] for entry in entries] == sorted(
            documents, key=lambda document: document.name
        )
        assert {entry["version"] for entry in entries} == set(current)
        content = response.content.decode()
        for document, before, version in zip(documents, replaced, current, strict=True):
            assert version_address(document, version.number) in content
            assert version_address(document, before.number) not in content

    def test_agreeing_to_all_of_them_records_each_and_redirects_once(
        self, signed_in, user
    ):
        versions = [published(DocumentFactory()) for _ in range(3)]

        response = signed_in.post(agreement_address(), self.submission(versions))

        assert response.status_code == 302
        assert response["Location"] == "/dashboard/"
        recorded = Acceptance.objects.for_person(user)
        assert set(recorded.values_list("version", flat=True)) == {
            version.pk for version in versions
        }
        assert recorded.count() == 3

    def test_agreeing_to_two_records_them_and_lists_only_the_third(
        self, signed_in, user
    ):
        first, second, third = (
            published(DocumentFactory(name=name)) for name in ("A", "B", "C")
        )

        response = signed_in.post(
            agreement_address(),
            self.submission([first, second, third], [first, second]),
        )

        assert response.status_code == 200
        assert response.context["missing"]
        assert [entry["version"] for entry in response.context["entries"]] == [third]
        assert set(Acceptance.objects.values_list("version", flat=True)) == {
            first.pk,
            second.pk,
        }

    def test_agreeing_to_the_third_goes_to_the_destination_first_given(self, signed_in):
        first, second = (published(DocumentFactory(name=n)) for n in ("A", "B"))
        opened = signed_in.get(agreement_address("/dashboard/?tab=2"))
        destination = opened.context["destination"]

        again = signed_in.post(
            agreement_address(),
            self.submission([first, second], [first], destination=destination),
        )
        response = signed_in.post(
            agreement_address(),
            self.submission([second], destination=again.context["destination"]),
        )

        assert again.status_code == 200
        assert response.status_code == 302
        assert response["Location"] == "/dashboard/?tab=2"

    def test_entries_are_in_name_order_on_every_request(self, signed_in):
        versions = {
            name: published(DocumentFactory(name=name))
            for name in ("Charlie", "Alpha", "Delta", "Bravo")
        }
        names = ["Alpha", "Bravo", "Charlie", "Delta"]

        opened = signed_in.get(agreement_address())
        asked_again = signed_in.post(
            agreement_address(),
            self.submission(list(versions.values()), [versions["Bravo"]]),
        )

        assert [entry["document"].name for entry in opened.context["entries"]] == names
        assert [entry["document"].name for entry in asked_again.context["entries"]] == [
            "Alpha",
            "Charlie",
            "Delta",
        ]

    def test_a_version_published_after_the_page_was_drawn_is_not_recorded(
        self, signed_in, user
    ):
        replaced = DocumentFactory(name="A")
        old = published(replaced, "Old")
        kept = published(DocumentFactory(name="B"))
        listed = self.submission([old, kept])
        new = published(replaced, "New")

        response = signed_in.post(agreement_address(), listed)

        assert response.status_code == 200
        assert response.context["changed"]
        assert not response.context.get("missing")
        assert [entry["version"] for entry in response.context["entries"]] == [new]
        assert list(Acceptance.objects.values_list("version", flat=True)) == [kept.pk]

    def test_a_document_published_after_the_page_was_drawn_is_listed_as_changed(
        self, signed_in
    ):
        drawn = published(DocumentFactory(name="A"))
        listed = self.submission([drawn])
        added = published(DocumentFactory(name="B"))

        response = signed_in.post(agreement_address(), listed)

        assert response.status_code == 200
        assert response.context["changed"]
        assert not response.context.get("missing")
        assert [entry["version"] for entry in response.context["entries"]] == [added]
        assert list(Acceptance.objects.values_list("version", flat=True)) == [drawn.pk]

    def test_a_submission_that_lists_nothing_is_drawn_as_changed(self, signed_in):
        first, second = (published(DocumentFactory(name=name)) for name in ("A", "B"))
        submission = {"agree": [first.pk], "next": "/dashboard/"}

        response = signed_in.post(agreement_address(), submission)

        assert response.status_code == 200
        assert response.context["changed"]
        assert not response.context.get("missing")
        assert [entry["version"] for entry in response.context["entries"]] == [second]

    def test_a_document_no_longer_outstanding_is_passed_over(self, signed_in, user):
        elsewhere, became_notice, kept, left = (
            published(DocumentFactory(name=name)) for name in ("A", "B", "C", "D")
        )
        listed = [elsewhere, became_notice, kept, left]
        submission = self.submission(listed, [elsewhere, became_notice, kept])
        Acceptance.objects.record(user, elsewhere)
        Document.objects.filter(pk=became_notice.document_id).update(
            kind=Document.Kind.NOTICE
        )

        response = signed_in.post(agreement_address(), submission)

        assert response.status_code == 200
        assert not response.context.get("failed")
        assert not response.context.get("changed")
        assert set(Acceptance.objects.values_list("version", flat=True)) == {
            elsewhere.pk,
            kept.pk,
        }
        assert [entry["version"] for entry in response.context["entries"]] == [left]

    def test_the_query_count_of_opening_the_page_does_not_grow_with_the_documents(
        self, signed_in
    ):
        published(DocumentFactory())
        signed_in.get(agreement_address())  # warm caches
        with CaptureQueriesContext(connection) as small:
            signed_in.get(agreement_address())
        for _ in range(9):
            published(DocumentFactory())

        with CaptureQueriesContext(connection) as large:
            signed_in.get(agreement_address())

        assert len(large) == len(small)

    def test_the_query_count_of_agreeing_to_all_does_not_grow_with_the_documents(
        self, signed_in
    ):
        warm = [published(DocumentFactory()) for _ in range(2)]
        signed_in.post(agreement_address(), self.submission(warm))
        one = [published(DocumentFactory())]
        with CaptureQueriesContext(connection) as small:
            signed_in.post(agreement_address(), self.submission(one))
        ten = [published(DocumentFactory()) for _ in range(10)]

        with CaptureQueriesContext(connection) as large:
            signed_in.post(agreement_address(), self.submission(ten))

        assert len(large) == len(small)

    def test_an_optional_entry_is_marked_so_and_its_toggle_is_not_required(
        self, signed_in, optional
    ):
        required = published(DocumentFactory(name="A"))
        agreed_either_way = published(DocumentFactory(name="B"))
        optional.add(agreed_either_way.document_id)

        response = signed_in.get(agreement_address())

        marked = {
            entry["version"]: entry["optional"] for entry in response.context["entries"]
        }
        assert marked == {required: False, agreed_either_way: True}
        toggles = self.toggles(response)
        assert "data-required" in toggles[str(required.pk)]
        assert "data-required" not in toggles[str(agreed_either_way.pk)]

    def test_agreeing_to_only_the_required_one_goes_on(self, signed_in, optional):
        required = published(DocumentFactory(name="A"))
        left = published(DocumentFactory(name="B"))
        optional.add(left.document_id)

        response = signed_in.post(
            agreement_address(), self.submission([required, left], [required])
        )

        assert response.status_code == 302
        assert list(Acceptance.objects.values_list("version", flat=True)) == [
            required.pk
        ]

    def test_agreeing_to_only_the_optional_one_records_it_and_asks_again(
        self, signed_in, optional
    ):
        required = published(DocumentFactory(name="A"))
        agreed = published(DocumentFactory(name="B"))
        optional.add(agreed.document_id)

        response = signed_in.post(
            agreement_address(), self.submission([required, agreed], [agreed])
        )

        assert response.status_code == 200
        assert response.context["missing"]
        assert list(Acceptance.objects.values_list("version", flat=True)) == [agreed.pk]

    def test_a_page_of_only_optional_documents_goes_on_with_nothing_agreed(
        self, signed_in, optional
    ):
        versions = [published(DocumentFactory()) for _ in range(2)]
        optional.update(version.document_id for version in versions)

        opened = signed_in.get(agreement_address())
        response = signed_in.post(agreement_address(), self.submission(versions, []))

        assert opened.status_code == 200
        assert response.status_code == 302
        assert not Acceptance.objects.exists()


@pytest.mark.django_db
class TestWhatChanged:
    """FS-008 US-5: a person asked to agree again sees what changed since they last
    agreed."""

    @staticmethod
    def summarised(document, summary, markdown=None):
        """Publish a new version of ``document`` carrying ``summary``."""
        version = VersionFactory(
            document=document,
            summary=summary,
            **({"markdown": markdown} if markdown else {}),
        )
        version.publish()
        return version

    def test_every_summary_since_the_version_accepted_is_listed_newest_first(
        self, signed_in, user
    ):
        document = DocumentFactory()
        accepted = self.summarised(document, "Not shown: accepted already")
        Acceptance.objects.record(user, accepted)
        second = self.summarised(document, "Second change")
        third = self.summarised(document, "Third change")

        response = signed_in.get(agreement_address())

        (entry,) = response.context["entries"]
        assert entry["changes"] == [third, second]

    def test_a_version_with_no_summary_is_passed_over(self, signed_in, user):
        document = DocumentFactory()
        Acceptance.objects.record(user, published(document, "First"))
        summarised = self.summarised(document, "What changed", "Second")
        published(document, "Third")

        response = signed_in.get(agreement_address())

        (entry,) = response.context["entries"]
        assert entry["changes"] == [summarised]

    def test_a_person_agreeing_for_the_first_time_sees_no_summary(self, signed_in):
        document = DocumentFactory()
        self.summarised(document, "First change", "First")
        self.summarised(document, "Second change", "Second")

        response = signed_in.get(agreement_address())

        (entry,) = response.context["entries"]
        assert entry["changes"] == []
        assert "Second change" not in response.content.decode()

    def test_the_summaries_are_on_the_page(self, signed_in, user):
        document = DocumentFactory()
        Acceptance.objects.record(user, published(document, "First"))
        self.summarised(document, "We now say how long we keep your address.")

        response = signed_in.get(agreement_address())

        assert "We now say how long we keep your address." in response.content.decode()

    def test_markup_in_a_summary_is_escaped(self, signed_in, user):
        document = DocumentFactory()
        Acceptance.objects.record(user, published(document, "First"))
        self.summarised(document, "<script>alert(1)</script>")

        content = signed_in.get(agreement_address()).content.decode()

        assert "<script>alert(1)</script>" not in content
        assert "&lt;script&gt;alert(1)&lt;/script&gt;" in content

    def test_the_query_count_does_not_grow_with_the_summaries(self, signed_in, user):
        def changed_since_accepted():
            document = DocumentFactory()
            Acceptance.objects.record(user, published(document, "First"))
            self.summarised(document, "Second change", "Second")
            self.summarised(document, "Third change", "Third")

        changed_since_accepted()
        signed_in.get(agreement_address())  # warm caches
        with CaptureQueriesContext(connection) as small:
            signed_in.get(agreement_address())
        for _ in range(9):
            changed_since_accepted()

        with CaptureQueriesContext(connection) as large:
            signed_in.get(agreement_address())

        assert len(large) == len(small)


@pytest.mark.django_db
class TestAgreementPageComparison:
    """FS-008 US-5: a document accepted at an earlier version links to the
    comparison with the version asked about, and #132's summaries stay beside it."""

    @staticmethod
    def link(content, document, older, newer):
        """The comparison anchor as written into the page, or ``None``."""
        href = comparison_href(document, older, newer)
        return re.search(rf"<a [^>]*{re.escape(href)}[^>]*>", content)

    def test_a_document_accepted_at_an_earlier_version_links_to_the_comparison(
        self, signed_in, user
    ):
        document = DocumentFactory()
        accepted = published(document, "First")
        Acceptance.objects.record(user, accepted)
        asked = published(document, "Second")

        content = signed_in.get(agreement_address()).content.decode()

        assert self.link(content, document, accepted, asked)

    def test_a_document_never_accepted_has_no_link(self, signed_in):
        document = DocumentFactory()
        published(document, "First")
        published(document, "Second")

        content = signed_in.get(agreement_address()).content.decode()

        assert reverse("mvp_compliance:comparison", args=[document.slug]) not in content

    def test_the_link_starts_from_the_newest_version_accepted(self, signed_in, user):
        document = DocumentFactory()
        first, second = (published(document, f"Wording {n}") for n in "12")
        asked = published(document, "Wording 3")
        Acceptance.objects.record(user, second)
        Acceptance.objects.record(user, first)

        content = signed_in.get(agreement_address()).content.decode()

        assert self.link(content, document, second, asked)
        assert not self.link(content, document, first, asked)

    def test_each_document_is_linked_or_not_as_it_was_agreed_before(
        self, signed_in, user
    ):
        before = DocumentFactory(name="A before")
        fresh = DocumentFactory(name="B fresh")
        accepted = published(before, "First")
        Acceptance.objects.record(user, accepted)
        asked = published(before, "Second")
        published(fresh)

        content = signed_in.get(agreement_address()).content.decode()

        assert self.link(content, before, accepted, asked)
        assert reverse("mvp_compliance:comparison", args=[fresh.slug]) not in content

    def test_get_entries_sets_since_itself(self, user, rf):
        document = DocumentFactory()
        accepted = published(document, "First")
        Acceptance.objects.record(user, accepted)
        published(document, "Second")
        fresh = DocumentFactory(name="Zed fresh")
        published(fresh)
        request = rf.get(agreement_address())
        request.user = user
        view = AgreementView()
        view.setup(request)

        entries = {e["document"]: e["since"] for e in view.get_entries()}

        assert entries == {document: accepted, fresh: None}

    def test_the_link_opens_in_a_new_tab_and_leaves_the_destination_alone(
        self, signed_in, user
    ):
        document = DocumentFactory()
        accepted = published(document, "First")
        Acceptance.objects.record(user, accepted)
        asked = published(document, "Second")
        before = signed_in.get(agreement_address("/dashboard/")).context["destination"]

        response = signed_in.get(agreement_address("/dashboard/"))

        anchor = self.link(response.content.decode(), document, accepted, asked)
        assert 'target="_blank"' in anchor.group(0)
        assert response.context["destination"] == before == "/dashboard/"
        hidden = [
            field for field in controls(response).inputs if field.get("name") == "next"
        ]
        assert [field["value"] for field in hidden] == ["/dashboard/"]

    def test_opening_the_comparison_records_nothing(self, signed_in, user):
        document = DocumentFactory()
        accepted = published(document, "First")
        Acceptance.objects.record(user, accepted)
        asked = published(document, "Second")
        before = Acceptance.objects.count()

        response = signed_in.get(
            reverse("mvp_compliance:comparison", args=[document.slug]),
            {"from": accepted.number, "to": asked.number},
        )

        assert response.status_code == 200
        assert Acceptance.objects.count() == before

    def test_the_summaries_still_render_beside_the_link(self, signed_in, user):
        document = DocumentFactory()
        accepted = published(document, "First")
        Acceptance.objects.record(user, accepted)
        asked = VersionFactory(document=document, summary="We keep less now.")
        asked.publish()

        content = signed_in.get(agreement_address()).content.decode()

        assert "We keep less now." in content
        assert self.link(content, document, accepted, asked)

    def test_the_query_count_does_not_grow_with_the_documents(
        self, signed_in, user, django_assert_num_queries
    ):
        def agreed_before():
            document = DocumentFactory()
            Acceptance.objects.record(user, published(document, "First"))
            published(document, "Second")

        agreed_before()
        signed_in.get(agreement_address())  # warm caches
        with CaptureQueriesContext(connection) as small:
            signed_in.get(agreement_address())
        for _ in range(4):
            agreed_before()

        with django_assert_num_queries(len(small)):
            signed_in.get(agreement_address())


def german_version(
    document,
    summary="",
    german_summary="",
    markdown="Original wording",
    wording="Deutscher Text",
):
    """Publish a version of ``document`` with a live German wording.

    Returns:
        The version and its German wording, whose summary is ``german_summary``.
    """
    version = VersionFactory(
        document=document, markdown=markdown, summary=summary, pending=True
    )
    row = TranslationFactory(
        version=version,
        language="de",
        markdown=wording,
        summary=german_summary,
        live=True,
    )
    version.publish()
    return version, row


def summarised(document, summary, markdown="Changed wording"):
    """Publish a version of ``document`` that has no translation and a summary."""
    return VersionFactory(
        document=document, summary=summary, markdown=markdown, published=True
    )


def drawn_as(client, response, language="de", **changes):
    """Submit what a browser would from ``response``, in ``language``.

    Every version listed is agreed to, and the page's own ``reading`` and
    ``shown`` fields go back as they were drawn, unless ``changes`` replaces them.
    """
    ids = [entry["version"].pk for entry in response.context["entries"]]
    data = {
        "agree": ids,
        "listed": ids,
        "next": "/dashboard/",
        "reading": response.context["reading_code"],
        "shown": response.context["shown_signature"],
    }
    data.update(changes)
    with translation.override(language):
        return client.post(agreement_address(), data)


@pytest.mark.django_db
@pytest.mark.usefixtures("site_languages")
class TestAgreementInTheReadersLanguage:
    """FS-016 US-2: the page that asks shows each document in the reader's language,
    says it is a translation, and the acceptance keeps the language and the notice."""

    @staticmethod
    def open_in(client, language="de"):
        """The agreement page, drawn for a reader whose language is ``language``."""
        return read_in(client, language, agreement_address())

    @staticmethod
    def notice(language="de"):
        """The notice the page draws for a reader in ``language``."""
        return TranslationNotice.for_agreement(ReaderLanguage(language))

    @pytest.fixture
    def optional(self, monkeypatch):
        """Make ``is_optional`` answer true for the documents put in the set."""
        chosen = set()
        monkeypatch.setattr(
            AgreementView, "is_optional", lambda view, document: document.pk in chosen
        )
        return chosen

    def test_a_translated_summary_is_shown_in_place_of_the_original(
        self, signed_in, user
    ):
        document = DocumentFactory()
        Acceptance.objects.record(user, published(document, "First"))
        german_version(document, "We keep less.", "Wir speichern weniger.")

        response = self.open_in(signed_in)

        (entry,) = response.context["entries"]
        (change,) = entry["changes"]
        assert change.shown_summary == "Wir speichern weniger."
        assert change.summary_language == "de"
        assert not change.summary_untranslated
        content = response.content.decode()
        assert wrapped_in(content, "de", "Wir speichern weniger.")
        assert "We keep less." not in content

    def test_the_link_to_the_document_leads_to_its_page_in_that_language(
        self, signed_in
    ):
        version, row = german_version(DocumentFactory())

        response = self.open_in(signed_in)

        address = version_address(version.document, version.number)
        assert address in response.content.decode()
        page = read_in(signed_in, "de", address)
        assert page.context["reading"] == row

    def test_the_notice_is_drawn_once_above_a_list_of_translated_documents(
        self, signed_in
    ):
        german_version(DocumentFactory())
        german_version(DocumentFactory())

        response = self.open_in(signed_in)

        notice = self.notice()
        assert response.context["notice"] == notice
        assert response.context["shows_translation"]
        assert response.content.decode().count(notice.text) == 1

    def test_a_person_who_never_agreed_before_is_shown_the_notice_for_a_translation(
        self, signed_in
    ):
        version, row = german_version(DocumentFactory())

        response = self.open_in(signed_in)

        (entry,) = response.context["entries"]
        assert entry["changes"] == []
        assert entry["translation"] == row
        assert response.context["shows_translation"]
        assert response.context["notice"] == self.notice()

    def test_each_row_has_a_link_to_the_original_of_its_version(self, signed_in):
        first = german_version(DocumentFactory(name="A first"))[0]
        second = published(DocumentFactory(name="B second"))

        response = self.open_in(signed_in)

        for entry, version in zip(
            response.context["entries"], (first, second), strict=True
        ):
            address = entry["original_url"]
            assert urlsplit(address).path == reverse(
                "mvp_compliance:document", args=[version.document.slug]
            )
            assert parse_qs(urlsplit(address).query) == {
                "version": [str(version.number)],
                "original": ["1"],
            }
            assert escape(address) in response.content.decode()
        original = read_in(
            signed_in, "de", response.context["entries"][0]["original_url"]
        )
        assert original.context["reading"] is None

    def test_a_page_showing_only_the_original_has_no_notice_and_no_link(
        self, signed_in
    ):
        published(DocumentFactory())

        response = self.open_in(signed_in)

        assert response.context["notice"] is None
        assert not response.context["shows_translation"]
        (entry,) = response.context["entries"]
        assert entry["translation"] is None
        assert entry["original_url"] == ""
        assert response.context["shown_signature"] == ""

    def test_an_original_summary_on_a_translated_page_is_marked_as_untranslated(
        self, signed_in, user
    ):
        german_version(DocumentFactory(name="A"))
        plain = DocumentFactory(name="B")
        Acceptance.objects.record(user, published(plain, "First"))
        summarised(plain, "Original change")

        response = self.open_in(signed_in)

        (change,) = response.context["entries"][1]["changes"]
        assert change.summary_untranslated
        assert change.shown_summary == "Original change"
        assert change.summary_language == ""
        assert wrapped_in(response.content.decode(), "en", "Original change")

    def test_a_translation_without_a_summary_leaves_the_original_summary_marked(
        self, signed_in, user
    ):
        document = DocumentFactory()
        Acceptance.objects.record(user, published(document, "First"))
        german_version(document, "Original change", "")

        response = self.open_in(signed_in)

        (change,) = response.context["entries"][0]["changes"]
        assert change.summary_untranslated
        assert change.shown_summary == "Original change"

    def test_an_original_summary_is_not_marked_on_a_page_showing_no_translation(
        self, signed_in, user
    ):
        document = DocumentFactory()
        Acceptance.objects.record(user, published(document, "First"))
        summarised(document, "Original change")

        response = self.open_in(signed_in)

        (change,) = response.context["entries"][0]["changes"]
        assert not change.summary_untranslated
        assert change.shown_summary == "Original change"

    def test_the_page_submits_the_language_and_the_translations_it_drew(
        self, signed_in, user
    ):
        document = DocumentFactory()
        Acceptance.objects.record(user, published(document, "First"))
        second, second_row = german_version(document, "Change", "Änderung")
        third, third_row = german_version(document, "", "", markdown="Third")

        response = self.open_in(signed_in)

        fields = {
            field["name"]: field["value"]
            for field in controls(response).inputs
            if field.get("name") in {"reading", "shown"}
        }
        assert fields["reading"] == "de"
        assert set(fields["shown"].split(",")) == {
            f"{second.pk}:{second_row.pk}",
            f"{third.pk}:{third_row.pk}",
        }
        assert response.context["shown_signature"] == fields["shown"]

    def test_agreeing_records_the_language_and_the_notice_as_printed(
        self, signed_in, user
    ):
        version = german_version(DocumentFactory())[0]
        opened = self.open_in(signed_in)

        response = drawn_as(signed_in, opened)

        assert response.status_code == 302
        acceptance = Acceptance.objects.get()
        assert acceptance.version == version
        assert acceptance.language == "de"
        assert acceptance.translation_notice == opened.context["notice"].text

    def test_a_recorded_notice_is_unchanged_when_the_catalogue_is_reworded(
        self, signed_in, user
    ):
        german_version(DocumentFactory())
        opened = self.open_in(signed_in)
        printed = opened.context["notice"].text
        drawn_as(signed_in, opened)
        key = (
            "Some of the documents below are shown in translation. What you agree to "
            "is the original, written in %(language)s. Use “%(link)s” beside a "
            "document to read it."
        )
        catalogue = translation.trans_real.translation("de")._catalog
        kept = catalogue[key]
        catalogue[key] = "Reworded since."
        try:
            reworded = self.notice().text
            held = produce(Acceptance.subject_of(user)).sections[0].entries
        finally:
            catalogue[key] = kept

        assert reworded == "Reworded since."
        assert [entry.notice for entry in held] == [printed]
        assert Acceptance.objects.get().translation_notice == printed

    def test_an_acceptance_on_a_page_showing_the_original_records_neither(
        self, signed_in
    ):
        published(DocumentFactory())
        opened = self.open_in(signed_in)

        drawn_as(signed_in, opened)

        acceptance = Acceptance.objects.get()
        assert acceptance.language == ""
        assert acceptance.translation_notice == ""

    def test_every_acceptance_from_a_translated_page_carries_the_notice(
        self, signed_in
    ):
        translated_version = german_version(DocumentFactory(name="A"))[0]
        original = published(DocumentFactory(name="B"))
        opened = self.open_in(signed_in)

        drawn_as(signed_in, opened)

        acceptances = {a.version: a for a in Acceptance.objects.all()}
        for version in (translated_version, original):
            assert acceptances[version].language == "de"
            assert acceptances[version].translation_notice == self.notice().text

    def test_a_translated_summary_alone_makes_the_page_a_translated_one(
        self, signed_in, user
    ):
        document = DocumentFactory()
        Acceptance.objects.record(user, published(document, "First"))
        german_version(document, "Change", "Änderung")
        current = published(document, "Third")
        opened = self.open_in(signed_in)

        drawn_as(signed_in, opened)

        acceptance = Acceptance.objects.get(version=current)
        assert acceptance.language == "de"
        assert acceptance.translation_notice == self.notice().text

    def test_a_translation_corrected_before_submitting_records_nothing(self, signed_in):
        version = german_version(DocumentFactory())[0]
        opened = self.open_in(signed_in)
        corrected = TranslationFactory(
            version=version, language="de", markdown="Korrigiert", live=True
        )

        response = drawn_as(signed_in, opened)

        assert response.status_code == 200
        assert response.context["changed"]
        assert not Acceptance.objects.exists()
        (entry,) = response.context["entries"]
        assert entry["translation"] == corrected
        assert response.context["shown_signature"] == f"{version.pk}:{corrected.pk}"

    def test_a_translation_put_live_before_submitting_records_nothing(self, signed_in):
        version = published(DocumentFactory())
        opened = self.open_in(signed_in)
        TranslationFactory(version=version, language="de", live=True)

        response = drawn_as(signed_in, opened)

        assert response.status_code == 200
        assert response.context["changed"]
        assert not Acceptance.objects.exists()

    def test_a_summary_translation_corrected_before_submitting_records_nothing(
        self, signed_in, user
    ):
        document = DocumentFactory()
        Acceptance.objects.record(user, published(document, "First"))
        version = german_version(document, "Change", "Änderung")[0]
        opened = self.open_in(signed_in)
        TranslationFactory(
            version=version, language="de", summary="Korrigiert", live=True
        )

        response = drawn_as(signed_in, opened)

        assert response.status_code == 200
        assert response.context["changed"]
        assert Acceptance.objects.count() == 1  # the earlier one

    def test_only_the_document_whose_translation_changed_is_left_unrecorded(
        self, signed_in
    ):
        stale = german_version(DocumentFactory(name="A"))[0]
        steady = german_version(DocumentFactory(name="B"))[0]
        opened = self.open_in(signed_in)
        TranslationFactory(version=stale, language="de", markdown="Neu", live=True)

        response = drawn_as(signed_in, opened)

        assert response.status_code == 200
        assert [entry["version"] for entry in response.context["entries"]] == [stale]
        assert Acceptance.objects.get().version == steady

    def test_an_original_agreed_beside_a_changed_translation_still_records_the_notice(
        self, signed_in
    ):
        stale = german_version(DocumentFactory(name="A"))[0]
        original = published(DocumentFactory(name="B"))
        opened = self.open_in(signed_in)
        TranslationFactory(version=stale, language="de", markdown="Neu", live=True)

        drawn_as(signed_in, opened)

        acceptance = Acceptance.objects.get(version=original)
        assert acceptance.language == "de"
        assert acceptance.translation_notice == opened.context["notice"].text

    def test_a_change_to_an_optional_document_alone_goes_on_as_it_does_today(
        self, signed_in, optional
    ):
        version = german_version(DocumentFactory())[0]
        optional.add(version.document.pk)
        opened = self.open_in(signed_in)
        TranslationFactory(version=version, language="de", markdown="Neu", live=True)

        response = drawn_as(signed_in, opened)

        assert response.status_code == 302
        assert not Acceptance.objects.exists()

    def test_the_language_submitted_decides_what_is_recorded(self, signed_in):
        german_version(DocumentFactory())
        opened = self.open_in(signed_in, "de")

        drawn_as(signed_in, opened, language="fr")

        acceptance = Acceptance.objects.get()
        assert acceptance.language == "de"
        assert acceptance.translation_notice == self.notice("de").text

    def test_a_language_the_site_does_not_offer_counts_as_a_change(self, signed_in):
        published(DocumentFactory())
        opened = self.open_in(signed_in)

        response = drawn_as(signed_in, opened, reading="it")

        assert response.status_code == 200
        assert response.context["changed"]
        assert not Acceptance.objects.exists()

    @pytest.mark.parametrize(
        "shown", ["garbled", "1:", ":1", "1:2:3", "a:b", "1" * 5000 + ":1"]
    )
    def test_a_signature_that_cannot_be_read_counts_as_a_change(self, signed_in, shown):
        german_version(DocumentFactory())
        opened = self.open_in(signed_in)

        response = drawn_as(signed_in, opened, shown=shown)

        assert response.status_code == 200
        assert response.context["changed"]
        assert not Acceptance.objects.exists()

    def test_a_translation_claimed_for_a_version_not_on_the_page_records_nothing(
        self, signed_in
    ):
        published(DocumentFactory())
        opened = self.open_in(signed_in)
        assert not opened.context["shown_signature"]

        drawn_as(signed_in, opened, shown="999999:1")

        acceptance = Acceptance.objects.get()
        assert acceptance.language == ""
        assert acceptance.translation_notice == ""

    def test_a_reader_in_the_main_language_is_served_and_recorded_as_the_original(
        self, signed_in
    ):
        german_version(DocumentFactory())

        opened = self.open_in(signed_in, "en")
        drawn_as(signed_in, opened, language="en")

        assert opened.context["notice"] is None
        assert opened.context["reading_code"] == ""
        assert "reading" not in {field.get("name") for field in controls(opened).inputs}
        acceptance = Acceptance.objects.get()
        assert acceptance.language == ""
        assert acceptance.translation_notice == ""

    def test_a_submission_without_the_fields_is_recorded_as_the_original(
        self, signed_in
    ):
        version = german_version(DocumentFactory())[0]
        ids = [version.pk]

        with translation.override("de"):
            response = signed_in.post(
                agreement_address(), {"agree": ids, "listed": ids, "next": "/x/"}
            )

        assert response.status_code == 302
        acceptance = Acceptance.objects.get()
        assert acceptance.language == ""
        assert acceptance.translation_notice == ""

    def test_the_main_language_submitted_means_the_original_was_shown(self, signed_in):
        german_version(DocumentFactory())
        opened = self.open_in(signed_in, "en")

        response = drawn_as(signed_in, opened, language="de", reading="en")

        assert response.status_code == 302
        assert Acceptance.objects.get().language == ""

    def test_a_project_template_without_the_fields_is_treated_as_showing_the_original(
        self, signed_in, project_templates
    ):
        german_version(DocumentFactory())
        with translation.override("de"):
            opened = signed_in.get(agreement_address("/dashboard/"))
            data = TestAgreementInAProject.submission(opened)
            response = signed_in.post(agreement_address(), data)

        assert "reading" not in data
        assert response.status_code == 302
        assert Acceptance.objects.get().language == ""

    def test_a_project_override_of_record_agreed_that_calls_super_keeps_both(
        self, signed_in, monkeypatch
    ):
        german_version(DocumentFactory())
        opened = self.open_in(signed_in)
        seen = []

        original = AgreementView.record_agreed

        def wrapped(view, versions):
            seen.append(view.shown)
            original(view, versions)

        monkeypatch.setattr(AgreementView, "record_agreed", wrapped)

        drawn_as(signed_in, opened)

        acceptance = Acceptance.objects.get()
        assert acceptance.language == "de"
        assert acceptance.translation_notice == self.notice().text
        assert seen == [
            TranslationShown(self.notice().text, "de", {acceptance.version_id: "de"})
        ]

    def test_the_view_has_no_shown_when_the_page_showed_the_original(
        self, signed_in, monkeypatch
    ):
        published(DocumentFactory())
        opened = self.open_in(signed_in)
        seen = []
        original = AgreementView.record_agreed

        def wrapped(view, versions):
            seen.append(view.shown)
            original(view, versions)

        monkeypatch.setattr(AgreementView, "record_agreed", wrapped)

        drawn_as(signed_in, opened)

        assert seen == [None]

    def test_the_page_makes_one_more_query_however_many_documents(self, signed_in):
        german_version(DocumentFactory())
        self.open_in(signed_in)  # warm caches
        with CaptureQueriesContext(connection) as small:
            self.open_in(signed_in)
        for _ in range(3):
            german_version(DocumentFactory())
        with CaptureQueriesContext(connection) as large:
            self.open_in(signed_in)

        assert len(large) == len(small)

    def test_the_extra_query_is_the_one_read_of_translations(self, signed_in):
        for _ in range(3):
            german_version(DocumentFactory())
        self.open_in(signed_in, "en")  # warm caches
        with CaptureQueriesContext(connection) as original:
            self.open_in(signed_in, "en")
        with CaptureQueriesContext(connection) as german:
            self.open_in(signed_in, "de")

        assert len(german) == len(original) + 1


@pytest.mark.django_db
class TestAgreementOnASingleLanguageSite:
    """FS-016 SC-005: a site offering one language sees the page as it was."""

    def test_no_field_and_no_notice_are_drawn_and_nothing_extra_is_recorded(
        self, signed_in, user
    ):
        document = DocumentFactory()
        Acceptance.objects.record(user, published(document, "First"))
        summarised(document, "Change")

        opened = signed_in.get(agreement_address())

        assert opened.context["notice"] is None
        assert opened.context["reading_code"] == ""
        assert not {"reading", "shown"} & {
            field.get("name") for field in controls(opened).inputs
        }
        drawn_as(signed_in, opened, language="en")
        assert Acceptance.objects.count() == 2
        assert not Acceptance.objects.exclude(language="", translation_notice="")


@pytest.mark.django_db
@pytest.mark.usefixtures("site_languages")
class TestOutstandingRow:
    """FS-016 US-2: the row still draws for a project that passes nothing new."""

    def draw(self, **context):
        document = DocumentFactory()
        version = published(document)
        return render_to_string(
            "tests/outstanding.html",
            {
                "document": document,
                "version": version,
                "field": {"name": "agree", "value": version.pk, "id": "agree-x"},
                "optional": False,
                "changes": [],
                "since": None,
                **context,
            },
        )

    def test_a_change_without_the_new_attributes_draws_its_own_summary(self):
        change = VersionFactory(summary="Own summary", published=True)

        drawn = self.draw(changes=[change])

        assert wrapped_in(drawn, SiteLanguages.main(), "Own summary")

    def test_the_link_to_the_original_is_drawn_only_when_an_address_is_given(self):
        assert "/original/" not in self.draw()
        assert 'href="/original/"' in self.draw(original="/original/")

    def test_the_link_to_the_document_names_the_language_of_a_translation(self):
        row = TranslationFactory(language="de")

        assert 'hreflang="de"' in self.draw(translation=row)
        assert "hreflang" not in self.draw()


@pytest.mark.django_db
class TestAgreementDestination:
    """FS-008 US-9: where a person is sent on to, and the person with nothing
    outstanding."""

    default = "/welcome/"

    @pytest.fixture
    def project_default(self, settings):
        """The project's own default destination, set to a path."""
        settings.MVP_COMPLIANCE_AGREEMENT_REDIRECT_URL = self.default

    @staticmethod
    def submission(listed, agreed=None, destination="/dashboard/"):
        """A submission listing ``listed`` and agreeing to ``agreed`` (default: all)."""
        agreed = listed if agreed is None else agreed
        return {
            "agree": [version.pk for version in agreed],
            "listed": [version.pk for version in listed],
            "next": destination,
        }

    @staticmethod
    def carried(response):
        """The destination the page's form carries for the next submission."""
        (field,) = [
            field for field in controls(response).inputs if field.get("name") == "next"
        ]
        return field["value"]

    def test_a_host_the_project_allows_is_a_destination(self, rf, user):
        class WithPartner(AgreementView):
            success_url_allowed_hosts = {"partner.example"}

        request = rf.get("/agree/", {"next": "https://partner.example/checkout/"})
        request.user = user
        view = WithPartner()
        view.setup(request)

        assert view.get_destination() == "https://partner.example/checkout/"

    def test_agreeing_to_everything_goes_on_to_a_destination_on_the_site(
        self, signed_in
    ):
        version = published(DocumentFactory())

        response = signed_in.post(
            agreement_address(),
            self.submission([version], destination="/checkout/?step=2"),
        )

        assert response.status_code == 302
        assert response["Location"] == "/checkout/?step=2"

    def test_a_person_with_nothing_outstanding_is_sent_on_and_shown_nothing(
        self, signed_in, user
    ):
        Acceptance.objects.record(user, published(DocumentFactory()))

        response = signed_in.get(agreement_address("/checkout/?step=2"))

        assert response.status_code == 302
        assert response["Location"] == "/checkout/?step=2"
        assert response.content == b""
        assert not response.templates

    def test_a_person_with_nothing_outstanding_and_no_destination_gets_the_default(
        self, signed_in, project_default
    ):
        response = signed_in.get(agreement_address())

        assert response.status_code == 302
        assert response["Location"] == self.default

    def test_nothing_outstanding_and_a_foreign_destination_gives_the_default(
        self, signed_in, project_default
    ):
        response = signed_in.get(agreement_address("https://elsewhere.example/"))

        assert response.status_code == 302
        assert response["Location"] == self.default

    @pytest.mark.parametrize(
        "destination",
        [
            "https://elsewhere.example/checkout/",
            "//elsewhere.example/checkout/",
            "javascript:alert(1)",
        ],
    )
    def test_a_destination_on_another_site_is_replaced_by_the_default(
        self, signed_in, project_default, destination
    ):
        version = published(DocumentFactory())

        shown = signed_in.get(agreement_address(destination))
        sent = signed_in.post(
            agreement_address(), self.submission([version], destination=destination)
        )

        assert shown.context["destination"] == self.default
        assert self.carried(shown) == self.default
        assert sent["Location"] == self.default

    def test_no_destination_gives_the_default(self, signed_in, project_default):
        version = published(DocumentFactory())

        shown = signed_in.get(agreement_address())
        sent = signed_in.post(
            agreement_address(), self.submission([version], destination="")
        )

        assert shown.context["destination"] == self.default
        assert sent["Location"] == self.default

    def test_with_no_setting_the_default_is_the_site_root(self, signed_in):
        version = published(DocumentFactory())

        sent = signed_in.post(
            agreement_address(), self.submission([version], destination="")
        )

        assert sent["Location"] == "/"

    @pytest.mark.parametrize(
        "default, address",
        [
            ("/welcome/", "/welcome/"),
            ("mvp_compliance:agreed", "/legal/agreed/"),
        ],
    )
    def test_the_default_is_the_path_or_url_name_the_project_set(
        self, signed_in, settings, default, address
    ):
        settings.MVP_COMPLIANCE_AGREEMENT_REDIRECT_URL = default
        version = published(DocumentFactory())

        sent = signed_in.post(
            agreement_address(), self.submission([version], destination="")
        )

        assert sent["Location"] == address

    @pytest.mark.parametrize(
        "destination",
        [
            "/legal/agree/",
            "/legal/agree/?x=1",
            "/legal/agree",
            "/legal/%61gree/",
            ".",
            "?x=1",
            "/legal/agree/%2e",
            "/legal/x/%2e%2e/agree/",
        ],
        ids=[
            "the address",
            "with a query string",
            "without the trailing slash",
            "with a percent-encoded letter",
            "as a dot",
            "as a bare query string",
            "with a percent-encoded dot",
            "through percent-encoded parent segments",
        ],
    )
    def test_the_pages_own_address_is_replaced_by_the_default(
        self, signed_in, project_default, destination
    ):
        version = published(DocumentFactory())

        shown = signed_in.get(agreement_address(destination))
        sent = signed_in.post(
            agreement_address(), self.submission([version], destination=destination)
        )

        assert shown.context["destination"] == self.default
        assert sent["Location"] == self.default

    def test_an_address_that_only_starts_like_the_page_is_followed(self, signed_in):
        version = published(DocumentFactory())

        sent = signed_in.post(
            agreement_address(),
            self.submission([version], destination="/legal/agree/more/"),
        )

        assert sent["Location"] == "/legal/agree/more/"

    def test_the_destination_first_given_is_in_the_form_after_a_failed_write(
        self, signed_in
    ):
        version = published(DocumentFactory())
        opened = signed_in.get(agreement_address("/checkout/?step=2"))

        with patch.object(AgreementView, "record_agreed", side_effect=DatabaseError):
            failed = signed_in.post(
                agreement_address(),
                self.submission([version], destination=self.carried(opened)),
            )
        sent = signed_in.post(
            agreement_address(),
            self.submission([version], destination=self.carried(failed)),
        )

        assert failed.status_code == 200
        assert self.carried(opened) == self.carried(failed) == "/checkout/?step=2"
        assert sent["Location"] == "/checkout/?step=2"

    def test_the_destination_first_given_is_in_the_form_after_a_partial_agreement(
        self, signed_in
    ):
        first, second = (published(DocumentFactory(name=n)) for n in ("A", "B"))
        opened = signed_in.get(agreement_address("/checkout/?step=2"))

        partial = signed_in.post(
            agreement_address(),
            self.submission([first, second], [first], destination=self.carried(opened)),
        )
        sent = signed_in.post(
            agreement_address(),
            self.submission([second], destination=self.carried(partial)),
        )

        assert partial.status_code == 200
        assert self.carried(partial) == "/checkout/?step=2"
        assert sent["Location"] == "/checkout/?step=2"

    def test_a_default_given_by_the_first_visit_is_what_a_later_submission_follows(
        self, signed_in, project_default
    ):
        version = published(DocumentFactory())
        opened = signed_in.get(agreement_address())

        sent = signed_in.post(
            agreement_address(),
            self.submission([version], destination=self.carried(opened)),
        )

        assert self.carried(opened) == self.default
        assert sent["Location"] == self.default


@pytest.mark.django_db
class TestAgreementInAProject:
    """FS-008 US-10, FS-014 US-3: the page belongs to the project's shell,
    its template can be replaced, and a project that mounts no package page is
    unaffected."""

    @staticmethod
    def submission(response):
        """What a browser sends from the page: every field, every toggle on."""
        data: dict[str, list[str]] = {}
        for field in controls(response).inputs:
            if "name" in field:
                data.setdefault(field["name"], []).append(field.get("value", ""))
        return data

    def test_the_page_renders_in_the_shell_with_no_project_template(self, signed_in):
        published(DocumentFactory())

        response = signed_in.get(agreement_address())

        names = [template.name for template in response.templates]
        assert names[0] == "mvp_compliance/agreement.html"
        assert "page_view.html" in names
        assert "mvp/base.html" in names

    def test_the_page_renders_the_project_template(self, signed_in, project_templates):
        document = DocumentFactory()
        published(document)

        response = signed_in.get(agreement_address())

        assert "project-agreement-page" in controls(response).ids
        (entry,) = response.context["entries"]
        assert entry["document"] == document

    def test_a_submission_from_the_project_template_records_and_goes_on(
        self, signed_in, project_templates, user
    ):
        version = published(DocumentFactory())
        opened = signed_in.get(agreement_address("/dashboard/"))

        response = signed_in.post(agreement_address(), self.submission(opened))

        assert response.status_code == 302
        assert response["Location"] == "/dashboard/"
        acceptance = Acceptance.objects.get()
        assert acceptance.version == version
        assert acceptance.subject == Acceptance.subject_of(user)

    @pytest.mark.urls("tests.urls_mvp_only")
    def test_a_project_mounting_only_django_mvp_passes_the_system_checks(self):
        call_command("check")

    @pytest.mark.urls("tests.urls_mvp_only")
    def test_a_project_mounting_only_django_mvp_still_records_from_code(self, user):
        version = published(DocumentFactory())

        Acceptance.objects.record(user, version)

        assert Acceptance.objects.get().version == version


@pytest.mark.django_db
class TestAgreementStrings:
    """FS-008: the page as rendered, title and trail included, claims nothing."""

    def test_the_rendered_page_claims_no_compliance_and_names_no_regulation(
        self, client, user
    ):
        published(DocumentFactory(name="Privacy policy"))
        client.force_login(user)

        content = client.get(agreement_address()).content.decode()

        lowered = re.sub(r"<[^>]+>", " ", content).lower()
        for word in FORBIDDEN_WORDS:
            assert word not in lowered, word


@pytest.mark.django_db
class TestAgreementEnforcement:
    """FS-008 US-4: the page that asks follows each document's enforcement, so it
    lets a person go exactly when the check does."""

    default = "/welcome/"

    @pytest.fixture(autouse=True)
    def project_default(self, settings):
        settings.MVP_COMPLIANCE_AGREEMENT_REDIRECT_URL = self.default

    @pytest.fixture
    def enforced(self):
        """The version in force of a document that stops a person."""
        return published(DocumentFactory())

    @pytest.fixture
    def unenforced(self):
        """The version in force of a document that is offered and never required."""
        return published(DocumentFactory(enforced=False))

    @staticmethod
    def submission(listed, agreed=None, destination="/dashboard/"):
        """A submission listing ``listed`` and agreeing to ``agreed`` (default: all)."""
        agreed = listed if agreed is None else agreed
        return {
            "agree": [version.pk for version in agreed],
            "listed": [version.pk for version in listed],
            "next": destination,
        }

    def test_agreeing_to_the_enforced_document_only_records_it_and_goes_on(
        self, signed_in, user, enforced, unenforced
    ):
        response = signed_in.post(
            agreement_address(),
            self.submission([enforced, unenforced], agreed=[enforced]),
        )

        assert response.status_code == 302
        assert response["Location"] == "/dashboard/"
        (acceptance,) = Acceptance.objects.for_person(user)
        assert acceptance.version == enforced

    def test_agreeing_to_both_records_both_and_goes_on(
        self, signed_in, user, enforced, unenforced
    ):
        response = signed_in.post(
            agreement_address(), self.submission([enforced, unenforced])
        )

        assert response.status_code == 302
        assert response["Location"] == "/dashboard/"
        recorded = {acceptance.version for acceptance in Acceptance.objects.all()}
        assert recorded == {enforced, unenforced}

    def test_agreeing_to_one_of_two_enforced_documents_shows_the_other(
        self, signed_in, user, enforced
    ):
        other = published(DocumentFactory())

        response = signed_in.post(
            agreement_address(), self.submission([enforced, other], agreed=[enforced])
        )

        assert response.status_code == 200
        (entry,) = response.context["entries"]
        assert entry["version"] == other
        assert not entry["optional"]
        assert Acceptance.objects.get().version == enforced

    def test_agreeing_to_the_unenforced_document_only_records_it_and_asks_again(
        self, signed_in, user, enforced, unenforced
    ):
        response = signed_in.post(
            agreement_address(),
            self.submission([enforced, unenforced], agreed=[unenforced]),
        )

        assert response.status_code == 200
        (entry,) = response.context["entries"]
        assert entry["version"] == enforced
        assert Acceptance.objects.get().version == unenforced

    def test_the_page_lists_both_and_only_the_unenforced_one_is_optional(
        self, signed_in, enforced, unenforced
    ):
        response = signed_in.get(agreement_address())

        assert response.status_code == 200
        optional = {
            entry["document"]: entry["optional"]
            for entry in response.context["entries"]
        }
        assert optional == {
            enforced.document: False,
            unenforced.document: True,
        }

    def test_the_required_entries_are_the_enforced_outstanding_documents(
        self, signed_in, user, enforced, unenforced
    ):
        published(DocumentFactory())
        Acceptance.objects.record(user, published(DocumentFactory()))
        published(DocumentFactory(kind=Document.Kind.NOTICE))

        response = signed_in.get(agreement_address())

        required = {
            entry["document"]
            for entry in response.context["entries"]
            if not entry["optional"]
        }
        assert required == set(Document.objects.enforced_outstanding_for(user))
        assert len(required) == 2

    @pytest.mark.parametrize(
        "destination", ["/checkout/?step=2", "https://elsewhere.example/", ""]
    )
    def test_only_unenforced_outstanding_and_an_address_sends_on_at_once(
        self, signed_in, unenforced, destination
    ):
        response = signed_in.get(agreement_address(destination))

        assert response.status_code == 302
        assert response.content == b""
        assert not response.templates
        expected = destination if destination.startswith("/") else self.default
        assert response["Location"] == expected

    def test_only_unenforced_outstanding_and_no_address_shows_the_page(
        self, signed_in, unenforced
    ):
        response = signed_in.get(agreement_address())

        assert response.status_code == 200
        (entry,) = response.context["entries"]
        assert entry["version"] == unenforced
        assert entry["optional"]

    def test_agreeing_to_the_only_unenforced_document_records_it_and_goes_on(
        self, signed_in, user, unenforced
    ):
        response = signed_in.post(
            agreement_address(), self.submission([unenforced], destination="")
        )

        assert response.status_code == 302
        assert response["Location"] == self.default
        assert Acceptance.objects.get().version == unenforced

    def test_agreeing_to_nothing_goes_on_to_the_default_destination(
        self, signed_in, unenforced
    ):
        response = signed_in.post(
            agreement_address(),
            self.submission([unenforced], agreed=[], destination=""),
        )

        assert response.status_code == 302
        assert response["Location"] == self.default
        assert not Acceptance.objects.exists()

    @pytest.mark.parametrize("destination", [None, "/checkout/", ""])
    def test_nothing_outstanding_sends_on_with_or_without_an_address(
        self, signed_in, user, destination
    ):
        Acceptance.objects.record(user, published(DocumentFactory()))
        Acceptance.objects.record(user, published(DocumentFactory(enforced=False)))

        response = signed_in.get(agreement_address(destination))

        assert response.status_code == 302
        assert response.content == b""

    def test_a_failed_write_sends_nobody_on_and_records_neither_document(
        self, signed_in, enforced, unenforced
    ):
        with patch.object(
            AgreementView, "record_agreed", side_effect=DatabaseError("failed")
        ):
            response = signed_in.post(
                agreement_address(), self.submission([enforced, unenforced])
            )

        assert response.status_code == 200
        assert response.context["failed"]
        assert not Acceptance.objects.exists()

    def test_enforcement_switched_off_after_the_page_was_drawn_is_honoured(
        self, signed_in, enforced
    ):
        other = published(DocumentFactory())
        Document.objects.filter(pk=other.document_id).update(enforced=False)

        response = signed_in.post(
            agreement_address(), self.submission([enforced, other], agreed=[enforced])
        )

        assert response.status_code == 302
        assert response["Location"] == "/dashboard/"

    def test_enforcement_switched_on_after_the_page_was_drawn_is_honoured(
        self, signed_in, enforced, unenforced
    ):
        Document.objects.filter(pk=unenforced.document_id).update(enforced=True)

        response = signed_in.post(
            agreement_address(),
            self.submission([enforced, unenforced], agreed=[enforced]),
        )

        assert response.status_code == 200
        (entry,) = response.context["entries"]
        assert entry["version"] == unenforced
        assert not entry["optional"]

    def test_a_stopped_person_agrees_to_the_enforced_document_and_arrives(
        self, signed_in, user, enforced, unenforced
    ):
        asked_for = reverse("account-center")

        with modify_settings(
            MIDDLEWARE={"append": "mvp_compliance.middleware.AgreementMiddleware"}
        ):
            stopped = signed_in.get(asked_for)
            opened = signed_in.get(stopped["Location"])
            sent = signed_in.post(
                agreement_address(),
                self.submission(
                    [enforced, unenforced],
                    agreed=[enforced],
                    destination=opened.context["destination"],
                ),
            )
            arrived = signed_in.get(sent["Location"])

        assert stopped.status_code == 302
        assert opened.status_code == 200
        assert sent["Location"] == asked_for
        assert arrived.status_code == 200
        (acceptance,) = Acceptance.objects.for_person(user)
        assert acceptance.version == enforced


def personal_data_address():
    return reverse("mvp_compliance:personal-data")


def confirm(client):
    """Record, as allauth's confirmation page does, that the person just confirmed."""
    session = client.session
    session[AUTHENTICATION_METHODS_SESSION_KEY] = [
        {"method": "password", "at": time.time(), "reauthenticated": True}
    ]
    session.save()


def listed_kinds(response):
    """The keys of the kinds the page lists, in the order it lists them."""
    return re.findall(r'data-section="([^"]+)"', response.content.decode())


@pytest.fixture
def collects():
    """Every ``collect`` the declared test kinds have, replaced by a recording mock."""
    with (
        patch.object(PersonalData, "collect") as base,
        patch("tests.kinds.Custom.collect") as custom,
    ):
        yield [base, custom]


@pytest.mark.django_db
class TestPersonalDataPage:
    """FS-012 US-1, US-2, US-6."""

    def test_without_a_declaration_the_route_does_not_exist_and_no_menu_entry_leads_to_it(
        self, rf, user
    ):
        request = rf.get(reverse("account-center"))
        request.user = user

        with pytest.raises(NoReverseMatch):
            personal_data_address()
        assert "personal-data" not in [
            child.name for child in AccountCenterMenu.process(request).descendants
        ]

    def test_with_a_declaration_the_route_resolves_and_the_menu_leads_to_it(
        self, declare, rf, user
    ):
        declare("tests.kinds.Notes")
        request = rf.get(reverse("account-center"))
        request.user = user

        entries = [
            child
            for child in AccountCenterMenu.process(request).descendants
            if child.name == "personal-data"
        ]

        assert [entry.url for entry in entries] == [personal_data_address()]

    def test_the_route_takes_no_argument(self, declare, user):
        declare("tests.kinds.Notes")

        with pytest.raises(NoReverseMatch):
            reverse("mvp_compliance:personal-data", args=[user.pk])

    def test_an_anonymous_get_goes_to_sign_in_and_collects_nothing(
        self, declare, client, collects
    ):
        declare("tests.kinds.Notes")

        response = client.get(personal_data_address())

        assert response.status_code == 302
        assert response["Location"].startswith(reverse("account_login"))
        assert not any(mock.called for mock in collects)

    def test_an_anonymous_post_goes_to_sign_in_and_collects_nothing(
        self, declare, client, collects
    ):
        declare("tests.kinds.Notes")

        response = client.post(personal_data_address())

        assert response.status_code == 302
        assert response["Location"].startswith(reverse("account_login"))
        assert not any(mock.called for mock in collects)

    @pytest.mark.parametrize("method", ["get", "post"])
    def test_a_person_who_has_not_confirmed_is_sent_to_confirm_and_nothing_is_collected(
        self, declare, client, user, collects, method
    ):
        declare("tests.kinds.Notes")
        client.force_login(user)

        response = getattr(client, method)(personal_data_address())

        assert response.status_code == 302
        assert response["Location"].startswith(reverse("account_reauthenticate"))
        assert not any(mock.called for mock in collects)

    def test_after_confirming_it_opens_and_collects_nothing(
        self, declare, client, user, collects
    ):
        declare("tests.kinds.Custom", "tests.kinds.Notes")
        client.force_login(user)
        confirm(client)

        response = client.get(personal_data_address())

        assert response.status_code == 200
        assert not any(mock.called for mock in collects)

    def test_an_empty_declaration_still_has_the_page(self, declare, client, user):
        declare()
        client.force_login(user)
        confirm(client)

        response = client.get(personal_data_address())

        assert response.status_code == 200

    def test_an_account_with_no_password_reaches_the_page_without_confirming(
        self, declare, client, user
    ):
        declare("tests.kinds.Notes")
        user.set_unusable_password()
        user.save()
        client.force_login(user)

        response = client.get(personal_data_address())

        assert response.status_code == 200

    def test_with_allauth_account_not_installed_the_page_is_not_found(
        self, declare, client, user, collects
    ):
        declare("tests.kinds.Notes")
        client.force_login(user)
        confirm(client)

        is_installed = apps.is_installed
        with patch.object(
            apps,
            "is_installed",
            side_effect=lambda name: name != "allauth.account" and is_installed(name),
        ):
            response = client.get(personal_data_address())

        assert response.status_code == 404
        assert not any(mock.called for mock in collects)


@pytest.mark.django_db
@pytest.mark.urls("tests.urls_package_only")
class TestPersonalDataPageWithoutTheAccountArea:
    """A project that mounts no account area has no page, whoever asks."""

    def test_the_page_is_not_found_for_a_confirmed_person(
        self, declare, client, user, collects
    ):
        declare("tests.kinds.Notes")
        client.force_login(user)
        confirm(client)

        response = client.get(personal_data_address())

        assert response.status_code == 404
        assert not any(mock.called for mock in collects)

    def test_the_page_is_not_found_for_an_anonymous_visitor(self, declare, client):
        declare("tests.kinds.Notes")

        assert client.get(personal_data_address()).status_code == 404


@pytest.fixture
def downloaded(declare, client, user, stored_files):
    """Download a copy as a confirmed person holding a note with a file."""
    declare("tests.kinds.Notes")
    note = NoteFactory(
        owner=user, title="Heron", attachment=ContentFile(b"bytes", name="heron.txt")
    )
    client.force_login(user)
    confirm(client)
    opened = []
    spooled = tempfile.SpooledTemporaryFile

    def spool(*args, **kwargs):
        opened.append(spooled(*args, **kwargs))
        return opened[-1]

    with patch("mvp_compliance.views.tempfile.SpooledTemporaryFile", side_effect=spool):
        response = client.post(personal_data_address())
    archive = zipfile.ZipFile(io.BytesIO(b"".join(response.streaming_content)))
    response.close()
    return {"response": response, "stream": opened[0], "archive": archive, "note": note}


@pytest.mark.django_db
class TestPersonalDataDownload:
    """FS-012 US-3, FS-011 US-2."""

    def test_it_answers_with_a_zip_attachment_named_for_the_day(self, downloaded):
        response = downloaded["response"]

        assert response.status_code == 200
        assert response["Content-Type"] == "application/zip"
        today = timezone.localdate()
        assert response["Content-Disposition"] == (
            f'attachment; filename="copy-of-your-data-{today:%Y-%m-%d}.zip"'
        )

    def test_the_zip_holds_the_page_the_data_and_the_file_with_its_bytes(
        self, downloaded
    ):
        archive = downloaded["archive"]
        path = f"files/notes/{downloaded['note'].pk}/attachment/heron.txt"

        assert set(archive.namelist()) == {"index.html", "data.json", path}
        assert archive.read(path) == b"bytes"

    def test_the_streamed_file_is_closed_when_the_response_is(self, downloaded):
        assert downloaded["stream"].closed

    def test_it_stores_nothing(self, declare, client, user, stored_files):
        declare("tests.kinds.Notes")
        NoteFactory(owner=user, attachment=ContentFile(b"bytes", name="heron.txt"))
        client.force_login(user)
        confirm(client)
        before = sorted(path for path in stored_files.rglob("*"))
        rows = (Note.objects.count(), Acceptance.objects.count())

        response = client.post(personal_data_address())
        b"".join(response.streaming_content)
        response.close()

        assert sorted(path for path in stored_files.rglob("*")) == before
        assert (Note.objects.count(), Acceptance.objects.count()) == rows


@pytest.mark.django_db
class TestPersonalDataRequest:
    """FS-012 US-3: the copy is asked for through a protected, uncached request."""

    def test_a_post_without_the_csrf_token_is_refused_and_makes_no_copy(
        self, declare, user
    ):
        declare("tests.kinds.Notes")
        client = Client(enforce_csrf_checks=True)
        client.force_login(user)
        confirm(client)

        response = client.post(personal_data_address())

        assert response.status_code == 403

    def test_the_refusal_holds_in_a_project_running_no_csrf_middleware(
        self, settings, declare, user
    ):
        settings.MIDDLEWARE = [
            name for name in settings.MIDDLEWARE if "csrf" not in name.lower()
        ]
        declare("tests.kinds.Notes")
        client = Client(enforce_csrf_checks=True)
        client.force_login(user)
        confirm(client)

        response = client.post(personal_data_address())

        assert response.status_code == 403

    def test_the_page_and_the_download_are_never_stored_by_a_cache(
        self, declare, client, user
    ):
        declare("tests.kinds.Notes")
        client.force_login(user)
        confirm(client)

        page = client.get(personal_data_address())
        download = client.post(personal_data_address())
        b"".join(download.streaming_content)
        download.close()

        assert "no-store" in page["Cache-Control"]
        assert "no-store" in download["Cache-Control"]


@pytest.mark.django_db
class TestPersonalDataCopyFails:
    """FS-012 US-5, US-7: a copy that cannot be made is not handed over."""

    @pytest.fixture
    def attempt(self, declare, client, user, stored_files, caplog):
        """Ask for a copy while ``path`` is declared and ``damage`` has been done."""
        opened = []
        spooled = tempfile.SpooledTemporaryFile

        def spool(*args, **kwargs):
            opened.append(spooled(*args, **kwargs))
            return opened[-1]

        def ask(path, damage=lambda: None):
            declare(path)
            note = NoteFactory(
                owner=user, attachment=ContentFile(b"bytes", name="heron.txt")
            )
            damage_done = damage(note)
            client.force_login(user)
            confirm(client)
            with (
                caplog.at_level(logging.ERROR, logger="mvp_compliance.views"),
                patch(
                    "mvp_compliance.views.tempfile.SpooledTemporaryFile",
                    side_effect=spool,
                ),
            ):
                response = client.post(personal_data_address())
            return {
                "response": response,
                "opened": opened,
                "records": [
                    r
                    for r in caplog.records
                    if r.name == "mvp_compliance.views" and r.levelno == logging.ERROR
                ],
                "damage": damage_done,
            }

        return ask

    @staticmethod
    def lose_the_file(note):
        note.attachment.storage.delete(note.attachment.name)

    @pytest.fixture(
        params=[
            ("tests.kinds.Failing", None, RuntimeError),
            ("tests.kinds.Notes", "lose_the_file", FileNotFoundError),
            ("tests.kinds.BrokenTemplate", None, NoReverseMatch),
            ("tests.kinds.Undumpable", None, TypeError),
        ],
        ids=["collect", "file", "template", "data"],
    )
    def failure(self, request, attempt):
        path, damage, original = request.param
        damage = getattr(self, damage) if damage else (lambda note: None)
        return path, original, attempt(path, damage)

    def test_it_answers_500_with_no_attachment(self, failure):
        _path, _original, result = failure

        assert result["response"].status_code == 500
        assert not result["response"].has_header("Content-Disposition")

    def test_it_draws_the_page_with_the_failure_alert(self, failure):
        _path, _original, result = failure

        response = result["response"]
        assert "data-copy-failed" in response.content.decode()
        assert response.context["failed"] is True

    def test_it_logs_an_error_naming_the_kind_with_the_original_attached(self, failure):
        path, original, result = failure

        (record,) = result["records"]
        assert path in record.getMessage()
        assert isinstance(record.exc_info[1], PersonalDataError)
        assert isinstance(record.exc_info[1].__cause__, original)

    def test_it_keeps_no_temporary_file_open(self, failure):
        _path, _original, result = failure

        assert all(file.closed for file in result["opened"])


@pytest.mark.django_db
class TestPersonalDataCopiedSignal:
    """FS-012 US-8: the project is told each time a copy is handed over."""

    @pytest.fixture
    def received(self):
        calls = []

        def receiver(sender, **kwargs):
            calls.append(kwargs)

        personal_data_copied.connect(receiver)
        yield calls
        personal_data_copied.disconnect(receiver)

    def test_it_is_sent_once_naming_the_person_and_the_kinds_the_copy_held(
        self, declare, client, user, received
    ):
        declare("tests.kinds.Custom", "tests.kinds.Notes")
        client.force_login(user)
        confirm(client)

        response = client.post(personal_data_address())

        assert response.status_code == 200
        assert len(received) == 1
        assert received[0]["user"] == user
        assert received[0]["kinds"] == ["custom"]

    def test_it_is_not_sent_when_the_copy_cannot_be_made(
        self, declare, client, user, received
    ):
        declare("tests.kinds.Failing")
        client.force_login(user)
        confirm(client)

        response = client.post(personal_data_address())

        assert response.status_code == 500
        assert received == []

    def test_a_failing_receiver_does_not_stop_the_download(
        self, declare, client, user, caplog
    ):
        def receiver(sender, **kwargs):
            raise RuntimeError("the project's own code failed")

        declare("tests.kinds.Notes")
        client.force_login(user)
        confirm(client)
        personal_data_copied.connect(receiver)
        try:
            response = client.post(personal_data_address())
        finally:
            personal_data_copied.disconnect(receiver)

        assert response.status_code == 200
        assert response["Content-Type"] == "application/zip"
        failure = next(
            record for record in caplog.records if record.name == "mvp_compliance.views"
        )
        assert failure.levelname == "ERROR"
        assert isinstance(failure.exc_info[1], RuntimeError)


def delete_address():
    return reverse("mvp_compliance:delete-account")


@pytest.fixture
def erasing():
    """Every ``erase`` the declared test kinds have, replaced by a recording mock."""
    with (
        patch.object(PersonalData, "erase") as base,
        patch("tests.kinds.Erases.erase") as own,
    ):
        yield [base, own]


@pytest.mark.django_db
class TestDeleteAccountPage:
    """FS-013 US-1, US-2, US-6."""

    def test_without_a_declaration_the_route_does_not_exist_and_no_menu_entry_leads_to_it(
        self, rf, user
    ):
        request = rf.get(reverse("account-center"))
        request.user = user

        with pytest.raises(NoReverseMatch):
            delete_address()
        assert "delete-account" not in [
            child.name for child in AccountCenterMenu.process(request).descendants
        ]

    @pytest.mark.parametrize(
        "paths",
        [
            ["tests.kinds.Notes"],
            ["tests.kinds.DeletesNotes", "tests.kinds.Notes"],
        ],
        ids=["silent", "mixed"],
    )
    def test_while_a_kind_says_nothing_there_is_no_route_and_no_menu_entry(
        self, declare, rf, user, paths
    ):
        declare(*paths)
        request = rf.get(reverse("account-center"))
        request.user = user

        with pytest.raises(NoReverseMatch):
            delete_address()
        assert "delete-account" not in [
            child.name for child in AccountCenterMenu.process(request).descendants
        ]

    def test_when_every_kind_says_how_the_route_resolves_and_the_menu_leads_to_it(
        self, declare, rf, user
    ):
        declare("tests.kinds.DeletesNotes", "tests.kinds.WithAccount")
        request = rf.get(reverse("account-center"))
        request.user = user

        entries = [
            child
            for child in AccountCenterMenu.process(request).descendants
            if child.name == "delete-account"
        ]

        assert [entry.url for entry in entries] == [delete_address()]

    def test_the_route_takes_no_argument(self, declare, user):
        declare("tests.kinds.DeletesNotes")

        with pytest.raises(NoReverseMatch):
            reverse("mvp_compliance:delete-account", args=[user.pk])

    @pytest.mark.parametrize("method", ["get", "post"])
    def test_an_anonymous_request_goes_to_sign_in_and_deletes_nothing(
        self, declare, client, user, erasing, method
    ):
        declare("tests.kinds.Erases")

        response = getattr(client, method)(delete_address())

        assert response.status_code == 302
        assert response["Location"].startswith(reverse("account_login"))
        assert type(user).objects.filter(pk=user.pk).exists()
        assert not any(mock.called for mock in erasing)

    @pytest.mark.parametrize("method", ["get", "post"])
    def test_a_person_who_has_not_confirmed_is_sent_to_confirm_and_nothing_is_deleted(
        self, declare, client, user, erasing, method
    ):
        declare("tests.kinds.Erases")
        client.force_login(user)

        response = getattr(client, method)(delete_address())

        assert response.status_code == 302
        assert response["Location"].startswith(reverse("account_reauthenticate"))
        assert type(user).objects.filter(pk=user.pk).exists()
        assert not any(mock.called for mock in erasing)

    def test_after_confirming_it_lists_the_account_then_every_kind_in_order(
        self, declare, client, user, erasing
    ):
        declare("tests.kinds.WithAccount", "tests.kinds.DeletesNotes")
        client.force_login(user)
        confirm(client)

        response = client.get(delete_address())

        assert response.status_code == 200
        assert listed_kinds(response) == ["account", "withaccount", "deletesnotes"]
        assert type(user).objects.filter(pk=user.pk).exists()
        assert not any(mock.called for mock in erasing)

    def test_the_agreements_are_kept_by_default(self, declare, client, user):
        declare("tests.kinds.DeletesNotes")
        client.force_login(user)
        confirm(client)

        response = client.get(delete_address())

        assert 'data-kept="agreements"' in response.content.decode()
        assert "agreements" not in listed_kinds(response)

    def test_the_agreements_are_listed_as_deleted_when_they_do_not_survive(
        self, settings, declare, client, user
    ):
        # settings before declare: declare's override is enabled after this one,
        # so it has to be torn down first or it restores the changed setting.
        settings.MVP_COMPLIANCE_ACCEPTANCES_SURVIVE_ACCOUNT_REMOVAL = False
        declare("tests.kinds.DeletesNotes")
        client.force_login(user)
        confirm(client)

        response = client.get(delete_address())

        assert 'data-kept="' not in response.content.decode()
        assert listed_kinds(response) == ["account", "deletesnotes", "agreements"]

    def test_the_link_to_the_copy_is_present(self, declare, client, user):
        declare("tests.kinds.DeletesNotes")
        client.force_login(user)
        confirm(client)

        response = client.get(delete_address())

        assert response.context["copy_url"] == personal_data_address()
        assert personal_data_address() in response.content.decode()

    @pytest.mark.parametrize("method", ["get", "post"])
    def test_an_account_with_no_password_reaches_the_page_without_confirming(
        self, declare, client, user, method
    ):
        declare("tests.kinds.DeletesNotes")
        user.set_unusable_password()
        user.save()
        client.force_login(user)

        response = getattr(client, method)(delete_address())

        assert response.status_code == 200

    def test_with_allauth_account_not_installed_the_page_is_not_found(
        self, declare, client, user, erasing
    ):
        declare("tests.kinds.Erases")
        client.force_login(user)
        confirm(client)

        is_installed = apps.is_installed
        with patch.object(
            apps,
            "is_installed",
            side_effect=lambda name: name != "allauth.account" and is_installed(name),
        ):
            response = client.get(delete_address())

        assert response.status_code == 404
        assert not any(mock.called for mock in erasing)


@pytest.mark.django_db
@pytest.mark.urls("tests.urls_package_only")
class TestDeleteAccountPageWithoutTheAccountArea:
    """A project that mounts no account area has no page, whoever asks."""

    def test_the_page_is_not_found_for_a_confirmed_person(
        self, declare, client, user, erasing
    ):
        declare("tests.kinds.Erases")
        client.force_login(user)
        confirm(client)

        response = client.get(delete_address())

        assert response.status_code == 404
        assert not any(mock.called for mock in erasing)

    def test_the_page_is_not_found_for_an_anonymous_visitor(self, declare, client):
        declare("tests.kinds.Erases")

        assert client.get(delete_address()).status_code == 404


def error_codes(response):
    """The codes of the errors the confirmation field was refused with."""
    return [e.code for e in response.context["form"].errors.as_data()["confirmation"]]


@pytest.fixture
def leaving(declare, client, user):
    """A confirmed person holding a note of each deleted kind, on the delete page."""
    declare("tests.kinds.DeletesNotes", "tests.kinds.WithAccount")
    NoteFactory(owner=user)
    client.force_login(user)
    confirm(client)
    return user


@pytest.mark.django_db
class TestDeleteAccountSubmit:
    """FS-013 US-2, US-3."""

    @pytest.mark.parametrize(
        ("data", "code"),
        [
            ({}, "required"),
            ({"confirmation": ""}, "required"),
            ({"confirmation": "x"}, "mismatch"),
        ],
        ids=["absent", "empty", "wrong"],
    )
    def test_an_empty_or_wrong_confirmation_deletes_nothing_and_says_why(
        self, client, leaving, data, code
    ):
        response = client.post(delete_address(), data)

        assert response.status_code == 200
        assert error_codes(response) == [code]
        assert "data-not-deleted" in response.content.decode()
        assert type(leaving).objects.filter(pk=leaving.pk).exists()

    def test_opening_the_page_asks_for_confirmation_and_deletes_nothing(
        self, client, leaving
    ):
        response = client.get(delete_address())

        page = controls(response)
        assert [f for f in page.inputs if f.get("name") == "confirmation"]
        assert "data-not-deleted" not in response.content.decode()
        assert Note.objects.filter(owner=leaving).count() == 1

    def test_an_account_with_no_email_is_asked_for_its_username(
        self, declare, client, user
    ):
        declare("tests.kinds.DeletesNotes")
        user.email = ""
        user.save()
        client.force_login(user)
        confirm(client)

        refused = client.post(
            delete_address(), {"confirmation": "somebody@example.com"}
        )
        accepted = client.post(delete_address(), {"confirmation": user.get_username()})

        assert error_codes(refused) == ["mismatch"]
        assert accepted.status_code == 302
        assert not type(user).objects.filter(pk=user.pk).exists()

    @pytest.mark.parametrize("shape", [str.upper, lambda value: f"  {value}  "])
    def test_the_address_is_compared_ignoring_case_and_surrounding_spaces(
        self, client, leaving, shape
    ):
        response = client.post(delete_address(), {"confirmation": shape(leaving.email)})

        assert response.status_code == 302
        assert not type(leaving).objects.filter(pk=leaving.pk).exists()

    def test_a_correct_confirmation_deletes_the_account_and_every_kind_and_signs_out(
        self, client, leaving
    ):
        other = NoteFactory()

        response = client.post(delete_address(), {"confirmation": leaving.email})

        assert response.status_code == 302
        assert response["Location"] == reverse("mvp_compliance:account-deleted")
        assert not type(leaving).objects.filter(pk=leaving.pk).exists()
        assert list(Note.objects.all()) == [other]
        assert "_auth_user_id" not in client.session

    def test_another_browser_signed_in_as_the_account_is_signed_out_too(
        self, client, leaving
    ):
        second = Client()
        second.force_login(leaving)
        assert second.get(reverse("mvp_compliance:agreed")).status_code == 200

        client.post(delete_address(), {"confirmation": leaving.email})

        response = second.get(reverse("mvp_compliance:agreed"))
        assert response.status_code == 302
        assert response["Location"].startswith(reverse("account_login"))

    def test_the_deleted_page_answers_an_anonymous_request(self, client, leaving):
        assert client.get(reverse("mvp_compliance:account-deleted")).status_code == 200

    def test_signing_in_with_the_old_details_fails(self, client, leaving):
        username = leaving.get_username()
        client.post(delete_address(), {"confirmation": leaving.email})

        assert not Client().login(username=username, password="password")

    def test_a_post_made_before_confirming_completes_once_the_confirmation_replays_it(
        self, declare, user
    ):
        declare("tests.kinds.DeletesNotes")
        NoteFactory(owner=user)
        client = Client(enforce_csrf_checks=True)
        client.force_login(user)
        token = client.get(reverse("account_reauthenticate")).context["csrf_token"]

        sent = client.post(
            delete_address(),
            {"confirmation": user.email, "csrfmiddlewaretoken": str(token)},
        )
        assert sent.status_code == 302
        assert type(user).objects.filter(pk=user.pk).exists()

        client.post(
            sent["Location"],
            {"password": "password", "csrfmiddlewaretoken": str(token)},
        )

        assert not type(user).objects.filter(pk=user.pk).exists()
        assert not Note.objects.exists()

    def test_the_page_is_never_stored_by_a_cache(self, declare, client, user):
        declare("tests.kinds.DeletesNotes")
        client.force_login(user)
        confirm(client)

        response = client.get(delete_address())

        assert "no-store" in response["Cache-Control"]

    def test_a_post_without_the_csrf_token_is_refused(self, declare, user):
        declare("tests.kinds.DeletesNotes")
        client = Client(enforce_csrf_checks=True)
        client.force_login(user)
        confirm(client)

        response = client.post(delete_address(), {"confirmation": user.email})

        assert response.status_code == 403
        assert type(user).objects.filter(pk=user.pk).exists()


@pytest.mark.django_db
class TestDeleteAccountFails:
    """FS-013 US-4, US-9: a failing kind costs the person nothing."""

    def test_a_kind_that_fails_leaves_the_account_signed_in_and_says_so(
        self, declare, client, user, caplog
    ):
        declare("tests.kinds.DeletesNotes", "tests.kinds.Refuses")
        NoteFactory(owner=user)
        client.force_login(user)
        confirm(client)

        with caplog.at_level(logging.ERROR, logger="mvp_compliance.views"):
            response = client.post(delete_address(), {"confirmation": user.email})

        assert response.status_code == 500
        assert "data-deletion-failed" in response.content.decode()
        assert type(user).objects.filter(pk=user.pk).exists()
        assert Note.objects.filter(owner=user).count() == 1
        assert client.session["_auth_user_id"] == str(user.pk)
        (record,) = [r for r in caplog.records if r.name == "mvp_compliance.views"]
        assert "tests.kinds.Refuses" in record.getMessage()
        assert isinstance(record.exc_info[1].__cause__, RuntimeError)


@pytest.mark.django_db
class TestAccountDeletedSignal:
    """FS-013 US-11: the project is told once each deletion has committed."""

    @pytest.fixture
    def received(self):
        calls = []

        def receiver(sender, **kwargs):
            calls.append(kwargs)

        account_deleted.connect(receiver)
        yield calls
        account_deleted.disconnect(receiver)

    def test_it_is_sent_once_on_commit_naming_the_account_and_the_kinds(
        self, client, leaving, received, django_capture_on_commit_callbacks
    ):
        subject = Acceptance.subject_of(leaving)
        email = leaving.email

        with django_capture_on_commit_callbacks(execute=False) as callbacks:
            response = client.post(delete_address(), {"confirmation": email})
            assert received == []
        for callback in callbacks:
            callback()

        assert response.status_code == 302
        assert len(received) == 1
        assert received[0]["user"].email == email
        assert received[0]["subject"] == subject
        assert received[0]["kinds"] == ["deletesnotes", "withaccount"]

    def test_it_is_not_sent_when_the_deletion_fails(
        self, declare, client, user, received, django_capture_on_commit_callbacks
    ):
        declare("tests.kinds.DeletesNotes", "tests.kinds.Refuses")
        client.force_login(user)
        confirm(client)

        with django_capture_on_commit_callbacks(execute=True):
            response = client.post(delete_address(), {"confirmation": user.email})

        assert response.status_code == 500
        assert received == []

    def test_a_failing_receiver_leaves_the_account_deleted(
        self, client, leaving, caplog, django_capture_on_commit_callbacks
    ):
        def receiver(sender, **kwargs):
            raise RuntimeError("the project's own code failed")

        account_deleted.connect(receiver)
        try:
            with django_capture_on_commit_callbacks(execute=True):
                response = client.post(
                    delete_address(), {"confirmation": leaving.email}
                )
        finally:
            account_deleted.disconnect(receiver)

        assert response.status_code == 302
        assert response["Location"] == reverse("mvp_compliance:account-deleted")
        assert not type(leaving).objects.filter(pk=leaving.pk).exists()
        assert any(record.exc_info for record in caplog.records)


class PageTitle(HTMLParser):
    """Collects the text inside the page's ``page-title`` element."""

    void = {"area", "br", "col", "hr", "img", "input", "link", "meta", "source", "wbr"}

    def __init__(self):
        super().__init__()
        self.depth = 0
        self.text = []

    def handle_starttag(self, tag, attrs):
        if tag in self.void:
            return
        if self.depth:
            self.depth += 1
        elif "page-title" in (dict(attrs).get("class") or "").split():
            self.depth = 1

    def handle_endtag(self, tag):
        if self.depth and tag not in self.void:
            self.depth -= 1

    def handle_data(self, data):
        if self.depth:
            self.text.append(data)


def title_text(response):
    """The text of the page's title, its lead included, with spaces collapsed."""
    parser = PageTitle()
    parser.feed(response.content.decode())
    return " ".join("".join(parser.text).split())


@pytest.mark.django_db
class TestPageLead:
    """The line a view gives as its lead is drawn in the page's title, on every page."""

    @staticmethod
    def assert_lead_drawn(response):
        assert response.status_code == 200
        lead = " ".join(str(response.context["page"]["title_args"]["lead"]).split())
        assert lead
        assert lead in title_text(response)

    def test_the_document_page(self, client):
        document = DocumentFactory()
        published(document)

        self.assert_lead_drawn(client.get(document_address(document)))

    def test_the_comparison_page(self, client):
        document = DocumentFactory()
        first = published(document, "First wording")
        second = published(document, "Second wording")

        self.assert_lead_drawn(client.get(comparison_address(document, first, second)))

    def test_the_agreement_page(self, client, user):
        published(DocumentFactory())
        client.force_login(user)

        self.assert_lead_drawn(client.get(agreement_address()))

    def test_the_agreed_documents_page(self, client, user):
        accept(user, DocumentFactory())
        client.force_login(user)

        self.assert_lead_drawn(client.get(agreed_address()))

    def test_the_personal_data_page(self, declare, client, user, collects):
        declare("tests.kinds.Notes")
        client.force_login(user)
        confirm(client)

        self.assert_lead_drawn(client.get(personal_data_address()))

    def test_the_delete_account_page(self, declare, client, user):
        declare("tests.kinds.Erases")
        client.force_login(user)
        confirm(client)

        self.assert_lead_drawn(client.get(delete_address()))


@pytest.mark.django_db
class TestPendingIsNotPublishedToReaders:
    """A pending version is invisible to readers, as a draft is (FS-003 US-5)."""

    def test_a_document_with_only_a_pending_version_is_not_found_for_everybody(
        self, client, django_user_model
    ):
        document = DocumentFactory()
        VersionFactory(document=document, markdown="Pending wording", pending=True)
        signed_in = django_user_model.objects.create_user("reader", password="pw")
        staff = django_user_model.objects.create_user(
            "editor", password="pw", is_staff=True, is_superuser=True
        )

        assert client.get(document_address(document)).status_code == 404
        client.force_login(signed_in)
        assert client.get(document_address(document)).status_code == 404
        client.force_login(staff)
        assert client.get(document_address(document)).status_code == 404

    def test_a_document_with_only_a_pending_version_has_no_version_parameter_page(
        self, client
    ):
        document = DocumentFactory()
        first = published(document, "Published wording")
        VersionFactory(document=document, markdown="Pending wording", pending=True)

        response = client.get(version_address(document, first.number))

        assert response.status_code == 200
        assert response.context["version"] == first
        assert list(response.context["versions"]) == [first]
        content = response.content.decode()
        assert "Published wording" in content
        assert "Pending wording" not in content

    def test_a_pending_version_is_not_listed_in_the_switcher(self, client):
        document = DocumentFactory()
        published(document)
        VersionFactory(document=document, markdown="Pending wording", pending=True)

        content = client.get(document_address(document)).content.decode()

        assert "Pending wording" not in content
        assert content.count("?version=") == 1

    def test_a_pending_version_is_not_offered_for_comparison(self, client):
        document = DocumentFactory()
        published(document, "First wording")
        VersionFactory(document=document, markdown="Pending wording", pending=True)

        content = client.get(document_address(document)).content.decode()

        assert reverse("mvp_compliance:comparison", args=[document.slug]) not in content

    def test_a_pending_version_beside_the_one_in_force_leaves_the_page_showing_it(
        self, client
    ):
        document = DocumentFactory()
        current = published(document, "In force wording")
        VersionFactory(document=document, markdown="Pending wording", pending=True)

        response = client.get(document_address(document))

        assert current.html in response.content.decode()
        assert "Pending wording" not in response.content.decode()

    def test_a_pending_only_document_is_absent_from_the_side_list(self, client):
        shown = DocumentFactory(name="Privacy policy")
        published(shown)
        VersionFactory(
            document=DocumentFactory(name="Pending only"),
            markdown="Pending wording",
            pending=True,
        )

        response = client.get(document_address(shown))

        assert list(response.context["documents"]) == [shown]
        assert "Pending only" not in response.content.decode()

    def test_a_notice_with_only_a_pending_version_is_not_found(self, client):
        notice = DocumentFactory(name="Impressum", kind=Document.Kind.NOTICE)
        VersionFactory(document=notice, markdown="Pending wording", pending=True)

        assert client.get(document_address(notice)).status_code == 404


@pytest.mark.django_db
class TestPendingIsNotAgreedTo:
    """A pending version is not put to anybody to agree to (FS-003 US-5)."""

    def test_a_document_with_only_a_pending_version_is_not_listed_to_agree_to(
        self, signed_in
    ):
        VersionFactory(
            document=DocumentFactory(), markdown="Pending wording", pending=True
        )
        outstanding = DocumentFactory()
        published(outstanding)

        response = signed_in.get(agreement_address())

        listed = [entry["document"] for entry in response.context["entries"]]
        assert listed == [outstanding]

    def test_a_submission_naming_a_pending_version_records_nothing(
        self, signed_in, user
    ):
        listed = published(DocumentFactory())
        locked = VersionFactory(
            document=DocumentFactory(), markdown="Pending wording", pending=True
        )

        response = signed_in.post(
            agreement_address(), {"agree": [locked.pk], "listed": [listed.pk]}
        )

        assert response.status_code == 200
        assert not Acceptance.objects.exists()


@pytest.mark.django_db
class TestPublicPagesUnderLoginRequired:
    """The pages a person reads before signing up stay readable."""

    @pytest.fixture(autouse=True)
    def login_required(self, settings):
        settings.MIDDLEWARE = [
            *settings.MIDDLEWARE,
            "django.contrib.auth.middleware.LoginRequiredMiddleware",
        ]

    def test_the_document_the_comparison_and_the_page_after_deletion_are_public(
        self, client, declare
    ):
        declare("tests.kinds.DeletesNotes")
        document = DocumentFactory()
        first = published(document, "One")
        second = published(document, "Two")

        answers = [
            client.get(document_address(document)).status_code,
            client.get(comparison_address(document, first, second)).status_code,
            client.get(reverse("mvp_compliance:account-deleted")).status_code,
        ]

        assert answers == [200, 200, 200]

    def test_the_page_that_asks_still_wants_a_signed_in_person(self, client):
        response = client.get(reverse("mvp_compliance:agree"))

        assert response.status_code == 302
        assert response["Location"].startswith(reverse("account_login"))


class TestWithAllauthImportableButNotInstalled:
    def test_the_views_import_without_allauth_in_installed_apps(self, settings):
        import importlib.util

        without = [app for app in settings.INSTALLED_APPS if app != "allauth.account"]
        spec = importlib.util.spec_from_file_location(
            "views_without_allauth_account", mvp_compliance.views.__file__
        )
        module = importlib.util.module_from_spec(spec)

        with override_settings(INSTALLED_APPS=without):
            spec.loader.exec_module(module)

        assert module.PersonalDataView.requires_allauth is True


@pytest.mark.django_db
class TestComparisonPickersOfferSensiblePairs:
    @pytest.fixture
    def three(self):
        document = DocumentFactory()
        return document, [published(document, f"Wording {n}") for n in (1, 2, 3)]

    @staticmethod
    def numbers(versions):
        return [version.number for version in versions]

    def test_from_lists_only_older_versions_and_to_only_newer_ones(self, client, three):
        document, (first, second, third) = three

        response = client.get(comparison_address(document, second, third))

        assert (
            self.numbers(response.context["from_versions"])
            == [
                second.number,
                first.number,
            ][: len(response.context["from_versions"])]
        )
        assert third.number not in self.numbers(response.context["from_versions"])
        assert first.number not in self.numbers(response.context["to_versions"])
        assert self.numbers(response.context["to_versions"]) == [third.number]

    def test_a_version_compared_with_itself_still_answers_and_stays_selectable(
        self, client, three
    ):
        document, versions = three
        second = versions[1]

        response = client.get(comparison_address(document, second, second))

        assert response.status_code == 200
        assert second.number in self.numbers(response.context["from_versions"])
        assert second.number in self.numbers(response.context["to_versions"])


@pytest.mark.django_db
class TestPageTitlesAndLanguage:
    def test_a_replaced_version_and_a_comparison_have_titles_of_their_own(self, client):
        document = DocumentFactory(name="Privacy policy")
        first = published(document, "One")
        second = published(document, "Two")

        current = client.get(document_address(document)).context["version"]
        old = client.get(version_address(document, first.number))
        comparison = client.get(comparison_address(document, first, second))

        titles = [
            re.search(r"<title>(.*?)</title>", r.content.decode(), re.S)
            .group(1)
            .strip()
            for r in (client.get(document_address(document)), old, comparison)
        ]
        assert current.number == second.number
        assert len(set(titles)) == 3
        assert first.number in titles[1]
        assert first.number in titles[2] and second.number in titles[2]

    def test_the_wording_is_marked_with_the_sites_main_language_not_the_visitors(
        self, client, site_languages, settings
    ):
        settings.LANGUAGE_CODE = "en"
        document = DocumentFactory()
        published(document, "English wording")

        with translation.override("de"):
            content = client.get(document_address(document)).content.decode()

        prose = re.search(r'<div class="prose[^"]*"[^>]*>', content).group(0)
        assert 'lang="en"' in prose

    def test_a_template_tag_gives_the_language_the_wording_is_in(self, settings):
        from mvp_compliance.templatetags.mvp_compliance import wording_language

        settings.LANGUAGE_CODE = "en"

        assert wording_language() == "en"


@pytest.mark.django_db
class TestTheDeletedPageAndItsLink:
    def test_it_is_mounted_only_where_deletion_is_offered(self, declare):
        declare("tests.kinds.Notes")

        with pytest.raises(NoReverseMatch):
            reverse("mvp_compliance:account-deleted")

    def test_its_link_goes_to_the_logout_redirect_not_a_fixed_root(
        self, client, leaving, settings
    ):
        settings.LOGOUT_REDIRECT_URL = "/after/"

        response = client.get(reverse("mvp_compliance:account-deleted"))

        assert response.context["site_url"] == "/after/"

    def test_without_one_the_link_goes_to_the_root(self, client, leaving, settings):
        settings.LOGOUT_REDIRECT_URL = None

        response = client.get(reverse("mvp_compliance:account-deleted"))

        assert response.context["site_url"] == "/"


@pytest.mark.django_db
class TestDeletingTwiceDeletesOnce:
    def test_the_second_submission_erases_and_announces_nothing(self, user):
        from mvp_compliance.deletion import delete_account
        from tests.kinds import Erases

        Erases.erased.clear()
        kinds = [Erases()]
        pk = user.pk

        first = delete_account(user, kinds)
        second = delete_account(user, kinds)

        assert (first, second) == (True, False)
        assert Erases.erased == [pk]


@pytest.mark.django_db
class TestACopyThatCannotBeBuilt:
    @pytest.fixture
    def attempt_copy(self, declare, client, user, caplog):
        def ask(path):
            declare(path)
            client.force_login(user)
            confirm(client)
            with caplog.at_level(logging.ERROR, logger="mvp_compliance.views"):
                return client.post(personal_data_address()), caplog

        return ask

    @pytest.mark.parametrize(
        "path",
        ["tests.kinds.ShortRows", "tests.kinds.ReturnsNothing"],
    )
    def test_a_kind_that_returns_something_no_copy_can_be_drawn_from_fails_as_itself(
        self, attempt_copy, path
    ):
        response, caplog = attempt_copy(path)

        assert response.status_code == 500
        assert not response.has_header("Content-Disposition")
        assert path in caplog.text

    def test_any_other_failure_while_building_ends_in_the_same_alert(
        self, attempt_copy
    ):
        with patch(
            "mvp_compliance.personal_data.PersonalDataCopy.get_page",
            side_effect=ImproperlyConfigured("no stylesheet"),
        ):
            response, caplog = attempt_copy("tests.kinds.Notes")

        assert response.status_code == 500
        assert response.context["failed"] is True
        assert "the copy failed" in caplog.text

    def test_a_site_that_stores_naive_datetimes_gets_its_copy(
        self, declare, client, user
    ):
        # Declared before the setting changes, so its teardown restores a state
        # that still has time zones on.
        declare("tests.kinds.Dated")
        client.force_login(user)
        confirm(client)

        with override_settings(USE_TZ=False):
            response = client.post(personal_data_address())

        assert response.status_code == 200
        assert response["Content-Disposition"].endswith('.zip"')

    def test_the_page_names_files_only_when_a_kind_holds_some(
        self, declare, client, user
    ):
        client.force_login(user)
        confirm(client)

        declare("tests.kinds.Custom")
        without = client.get(personal_data_address()).context["holds_files"]
        declare("tests.kinds.Notes")
        with_files = client.get(personal_data_address()).context["holds_files"]

        assert (without, with_files) == (False, True)


@pytest.mark.django_db
class TestTheCopyHoldsTheAddressAgreedFrom:
    def test_a_column_for_it_exists_when_an_acceptance_holds_one(self, user):
        from mvp_compliance.personal_data import AgreementsPersonalData

        AcceptanceFactory(user=user, ip_address="203.0.113.9")

        section = AgreementsPersonalData().collect(user)

        assert "ip_address" in [column[0] for column in section.columns]
        assert "203.0.113.9" in section.rows[0]
        assert all(len(row) == len(section.columns) for row in section.rows)

    def test_no_column_when_none_holds_one(self, user):
        from mvp_compliance.personal_data import AgreementsPersonalData

        AcceptanceFactory(user=user)

        section = AgreementsPersonalData().collect(user)

        assert "ip_address" not in [column[0] for column in section.columns]


@pytest.mark.django_db
class TestAnAgreementThatWasDroppedIsNotTreatedAsRecorded:
    def test_the_page_says_it_was_not_recorded_and_logs_an_error(
        self, client, user, caplog
    ):
        version = published(DocumentFactory(), "Wording")
        client.force_login(user)

        with (
            patch.object(AgreementView, "record_agreed"),
            caplog.at_level(logging.ERROR, logger="mvp_compliance.views"),
        ):
            response = client.post(
                reverse("mvp_compliance:agree"),
                {"agree": version.pk, "listed": version.pk},
            )

        assert response.status_code == 200
        assert response.context["failed"] is True
        assert "was not recorded" in caplog.text


@pytest.mark.django_db(transaction=True)
class TestDeletionUnderAtomicRequests:
    def test_a_foreign_key_that_refuses_the_commit_leaves_the_person_signed_in(
        self, declare, client, user
    ):
        from tests.models import Reference

        connection.settings_dict["ATOMIC_REQUESTS"] = True
        try:
            declare("tests.kinds.WithAccount")
            Reference.objects.create(owner=user)
            client.force_login(user)
            confirm(client)

            response = client.post(delete_address(), {"confirmation": user.email})

            assert response.status_code == 500
            assert type(user).objects.filter(pk=user.pk).exists()
            assert "_auth_user_id" in client.session
        finally:
            connection.settings_dict["ATOMIC_REQUESTS"] = False


def element_classes(content: str, marker: str) -> str:
    """The class attribute of the element that carries ``marker`` in its opening tag."""
    match = re.search(rf'<[^>]*{re.escape(marker)}[^>]*class="([^"]*)"', content)
    return match.group(1) if match else ""


@pytest.mark.django_db
class TestTheSwitcherIsThePrimaryButton:
    def test_the_version_switcher_is_primary_and_the_changes_dropdown_is_not(
        self, client
    ):
        document = DocumentFactory()
        published(document, "First")
        published(document, "Second")

        content = client.get(document_address(document)).content.decode()
        start = content.find("data-mvp-dropdown")
        end = content.find('id="document-list"', start)
        dropdowns = content[start:end].split("data-mvp-dropdown")

        switcher, changes = dropdowns[-2:]
        assert "btn-primary" in switcher
        assert "btn-primary" not in changes


@pytest.mark.django_db
@pytest.mark.urls("tests.urls_policies")
class TestUnderAnotherPrefix:
    def test_every_link_to_a_page_of_the_package_follows_the_prefix(self, client):
        document = DocumentFactory()
        first = published(document, "First")
        published(document, "Second")

        pages = [
            reverse("mvp_compliance:document", args=[document.slug]),
            f"{reverse('mvp_compliance:document', args=[document.slug])}"
            f"?version={first.number}",
        ]

        for address in pages:
            content = client.get(address).content.decode()
            hrefs = re.findall(r'href="(/[^"]*)"', content)
            ours = [
                h
                for h in hrefs
                if not h.startswith("/accounts/")
                and (f"/{document.slug}/" in h or "?version=" in h)
            ]
            assert address.startswith("/policies/")
            assert ours
            assert all(h.startswith("/policies/") for h in ours), (address, ours)


@pytest.mark.django_db
class TestTheComparisonNamesBothVersions:
    @pytest.fixture
    def pair(self):
        document = DocumentFactory()
        return document, published(document, "First"), published(document, "Second")

    def test_it_gives_each_versions_dates_in_force(self, client, pair):
        document, first, second = pair

        content = client.get(
            comparison_address(document, first, second)
        ).content.decode()

        assert date_format(timezone.localdate(first.published_at)) in content
        assert date_format(timezone.localdate(second.published_at)) in content
        sides = dict(
            client.get(comparison_address(document, first, second)).context["sides"]
        )
        assert sides["older"].pk == first.pk and sides["newer"].pk == second.pk
        assert sides["older"].replaced_at is not None
        assert sides["newer"].replaced_at is None

    def test_each_picker_keeps_the_other_end_fixed_and_marks_the_current_choice(
        self, client, pair
    ):
        document, first, second = pair
        third = published(document, "Third")

        content = client.get(
            comparison_address(document, second, third)
        ).content.decode()
        hrefs = re.findall(r'href="([^"]*\?from=[^"]*)"', content)

        froms = [h for h in hrefs if f"to={third.number}" in h]
        tos = [h for h in hrefs if f"from={second.number}&amp;to=" in h]
        assert {re.search(r"from=([^&]+)", h).group(1) for h in froms} == {
            first.number,
            second.number,
        }
        assert {re.search(r"to=([^&\"]+)", h).group(1) for h in tos} == {third.number}

    def test_the_stylesheet_that_underlines_and_strikes_is_linked(self, client, pair):
        document, first, second = pair
        content = client.get(
            comparison_address(document, first, second)
        ).content.decode()
        css = (
            Path(mvp_compliance.__file__).parent
            / "static"
            / "mvp_compliance"
            / "comparison.css"
        ).read_text()

        assert static("mvp_compliance/comparison.css") in content
        assert re.search(r"ins\s*\{[^}]*underline", css)
        assert re.search(r"del\s*\{[^}]*line-through", css)


@pytest.mark.django_db
class TestTheAgreePageDrawsWhatTheDataSays:
    @pytest.fixture
    def mixed(self, signed_in):
        """An optional document whose name sorts first and a required one after it."""
        optional = DocumentFactory(
            name="A document nobody has to agree to", enforced=False
        )
        required = DocumentFactory(name="B document everybody has to agree to")
        return published(optional), published(required)

    def test_required_documents_come_first_on_opening_and_after_a_partial_submission(
        self, signed_in, mixed
    ):
        optional, required = mixed
        expected = [required.pk, optional.pk]

        opened = signed_in.get(agreement_address())
        partial = signed_in.post(
            agreement_address(),
            {"listed": [optional.pk, required.pk]},
        )

        assert [e["version"].pk for e in opened.context["entries"]] == expected
        assert [e["version"].pk for e in partial.context["entries"]] == expected

    def test_the_trail_is_the_pages_own_title_alone(self, rf, user):
        view = AgreementView()
        view.setup(rf.get(agreement_address()))

        assert view.get_breadcrumbs() == [{"text": view.page_title}]

    @pytest.mark.parametrize("case", ["failed", "missing", "changed"])
    def test_each_message_is_drawn_once_and_above_the_title(
        self, signed_in, mixed, case
    ):
        optional, required = mixed
        data = {"agree": [], "listed": [optional.pk, required.pk]}
        if case == "changed":
            data["listed"] = []
        patched = patch.object(
            AgreementView, "record_agreed", side_effect=DatabaseError
        )
        if case == "failed":
            data["agree"] = [required.pk]
            with patched:
                response = signed_in.post(agreement_address(), data)
        else:
            response = signed_in.post(agreement_address(), data)

        content = response.content.decode()
        assert content.count('role="alert"') == 1
        assert content.index('role="alert"') < content.index("<h1")

    def test_an_http_destination_is_not_followed_when_the_request_was_secure(
        self, signed_in
    ):
        destination = "http://testserver/dashboard/"

        plain = signed_in.get(agreement_address(destination))
        secure = signed_in.get(agreement_address(destination), secure=True)

        assert plain["Location"] == destination
        assert secure["Location"] == "/"

    def test_what_is_recorded_is_the_versions_in_force_of_what_was_agreed_to_once(
        self, signed_in, mixed
    ):
        optional, required = mixed

        with patch.object(AgreementView, "record_agreed") as record:
            signed_in.post(
                agreement_address(),
                {"agree": [required.pk], "listed": [optional.pk, required.pk]},
            )
            signed_in.post(
                agreement_address(),
                {"agree": [], "listed": [optional.pk, required.pk]},
            )

        record.assert_called_once()
        assert [v.pk for v in record.call_args.args[0]] == [required.pk]


@pytest.mark.django_db
class TestTheListOfAgreedDocumentsDrawsWhatTheDataSays:
    def test_a_version_in_force_and_a_replaced_one_are_told_apart(
        self, signed_in, user
    ):
        document = DocumentFactory()
        first, second = accept(user, document, 2)

        content = signed_in.get(agreed_address()).content.decode()

        assert content.count("badge-success") == 1
        assert content.count("badge-ghost") == 1

    def test_the_earlier_versions_are_folded_inside_one_details_element(
        self, signed_in, user
    ):
        document = DocumentFactory()
        versions = accept(user, document, 6)

        content = signed_in.get(agreed_address()).content.decode()
        folded = content[content.index("<details") : content.index("</details>")]

        earlier = [a.version.number for a in versions[:3]]
        newest = [a.version.number for a in versions[-3:]]
        assert all(f"?version={number}" in folded for number in earlier)
        assert not any(f"?version={number}" in folded for number in newest)
        assert "3" in folded[: folded.index("</summary>")]

    def test_a_person_with_nothing_agreed_to_gets_no_table_and_no_fold(self, signed_in):
        content = signed_in.get(agreed_address()).content.decode()

        assert "<table" not in content
        assert "<details" not in content

    def test_a_newer_version_carries_its_number_and_the_day_it_came_into_force(
        self, signed_in, user
    ):
        document = DocumentFactory()
        accept(user, document, 1)
        newer = published(document, "Newer wording")

        content = signed_in.get(agreed_address()).content.decode()

        assert newer.number in content
        assert date_format(timezone.localdate(newer.published_at)) in content

    def test_a_subclass_that_sets_shown_first_changes_the_fold(self, rf, user):
        from mvp_compliance.views import AgreedDocumentsView

        class Short(AgreedDocumentsView):
            shown_first = 1

        document = DocumentFactory()
        accept(user, document, 2)
        accept(user, DocumentFactory(), 3)
        request = rf.get(agreed_address())
        request.user = user

        entries = Short.as_view()(request).context_data["entries"]
        folded = {entry["document"]: len(entry["earlier"]) for entry in entries}

        assert folded[document] == 0
        assert sorted(folded.values()) == [0, 2]

    def test_the_trail_is_the_account_area_then_the_page(self, rf, user):
        from mvp_compliance.views import AgreedDocumentsView

        view = AgreedDocumentsView()
        view.setup(rf.get(agreed_address()))

        assert view.get_breadcrumbs() == [
            {"text": "Account Center", "href": reverse("account-center")},
            {"text": view.page_title},
        ]


@pytest.mark.django_db
class TestProjectTemplatesForTheAccountPages:
    """FS-014 US-3, US-5 to US-7: a template at the same path replaces a page."""

    def test_the_agreement_template_is_given_the_count_of_required_entries(
        self, signed_in, project_templates
    ):
        published(DocumentFactory(name="A optional", enforced=False))
        published(DocumentFactory(name="B required"))

        response = signed_in.get(agreement_address())

        assert response.context["required_count"] == 1
        assert ">1</button>" in response.content.decode()

    def test_a_project_list_is_drawn_and_given_the_entries_documented(
        self, signed_in, user, project_templates
    ):
        document = DocumentFactory()
        accept(user, document, 5)
        newer = published(document, "Newer")

        response = signed_in.get(agreed_address())
        content = response.content.decode()

        assert "project-agreed-list" in content
        entry = response.context["entries"][0]
        assert set(entry) >= {"document", "shown", "earlier", "newer", "since"}
        assert f'data-newer="{newer.pk}"' in content
        assert 'data-shown="3"' in content and 'data-earlier="2"' in content

    def test_a_project_partial_for_the_rows_is_used_by_the_packages_list(
        self, signed_in, user, settings
    ):
        templates = [dict(engine) for engine in settings.TEMPLATES]
        templates[0]["DIRS"] = [Path(__file__).parent / "project_partials"]
        settings.TEMPLATES = templates
        accepted = accept(user, DocumentFactory(), 1)

        content = signed_in.get(agreed_address()).content.decode()

        assert f'data-project-row="{accepted[0].pk}"' in content

    def test_a_project_page_for_the_data_the_deletion_and_what_follows(
        self, project_templates, declare, client, user
    ):
        declare("tests.kinds.DeletesNotes")
        client.force_login(user)
        confirm(client)

        data = client.get(personal_data_address()).content.decode()
        delete = client.get(delete_address()).content.decode()
        deleted = client.get(reverse("mvp_compliance:account-deleted")).content.decode()

        assert "project-data-page" in data
        assert "project-delete-page" in delete
        assert "project-deleted-page" in deleted

    def test_the_form_in_a_project_template_deletes_the_account_and_sends_the_person_on(
        self, project_templates, declare, client, user
    ):
        declare("tests.kinds.DeletesNotes")
        client.force_login(user)
        confirm(client)
        page = client.get(delete_address())

        response = client.post(delete_address(), {"confirmation": user.email})

        assert page.context["form"].expected == user.email
        assert response["Location"] == reverse("mvp_compliance:account-deleted")
        assert not type(user).objects.filter(pk=user.pk).exists()
