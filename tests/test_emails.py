"""Tests for mvp_compliance.emails."""

import re

import pytest
from django.conf import settings
from django.contrib import admin
from django.core import mail
from django.test import RequestFactory, override_settings
from django.urls import include, path
from django.utils import translation

from mvp_compliance.emails import render_new_version_email, render_publication_email
from tests.factories import DocumentFactory, UserFactory, VersionFactory
from tests.test_admin import PACKAGE_DIR, catalog_entries

urlpatterns = [
    path("admin/", admin.site.urls),
    path("legal/", include("mvp_compliance.urls")),
]

SITE_URL = "https://example.com"

EMAIL_TEMPLATES = PACKAGE_DIR / "templates" / "mvp_compliance" / "email"
TRANSLATE_TAG_RE = re.compile(r'{%\s*(?:translate|trans)\s+(["\'])((?:(?!\1).)*)\1')
BLOCKTRANSLATE_RE = re.compile(
    r"{%\s*blocktranslate[^%]*%}(.*?){%\s*endblocktranslate\s*%}", re.DOTALL
)
VARIABLE_RE = re.compile(r"{{\s*(\w+)\s*}}")


def email_template_strings() -> set[str]:
    """Every translatable string in the email templates, as a catalog msgid.

    A ``blocktranslate`` body is turned into the msgid ``makemessages`` writes
    for it, each ``{{ name }}`` becoming ``%(name)s``.
    """
    strings: set[str] = set()
    for path_ in sorted(EMAIL_TEMPLATES.glob("*.txt")) + sorted(
        EMAIL_TEMPLATES.glob("*.html")
    ):
        text = path_.read_text(encoding="utf-8")
        strings.update(match.group(2) for match in TRANSLATE_TAG_RE.finditer(text))
        for block in BLOCKTRANSLATE_RE.findall(text):
            strings.add(VARIABLE_RE.sub(r"%(\1)s", block))
    return strings


def publish_two(publisher=None, name="Terms of service"):
    """Publish a document's first version, then a second, returning both."""
    document = DocumentFactory(name=name)
    first = VersionFactory(document=document, markdown="First wording")
    first.publish()
    second = VersionFactory(document=document, markdown="Second wording")
    second.publish(publisher=publisher)
    first.refresh_from_db()
    return first, second


@pytest.mark.django_db
@pytest.mark.urls(__name__)
class TestRenderPublicationEmail:
    def test_returns_a_subject_and_a_body_and_sends_nothing(self) -> None:
        replaced, version = publish_two(publisher=UserFactory())

        result = render_publication_email(version, replaced, SITE_URL)

        subject, body = result
        assert isinstance(subject, str)
        assert isinstance(body, str)
        assert mail.outbox == []

    def test_the_body_names_the_document_the_versions_and_the_publisher(self) -> None:
        publisher = UserFactory(username="ada")
        replaced, version = publish_two(publisher=publisher)

        subject, body = render_publication_email(version, replaced, SITE_URL)

        assert "Terms of service" in subject
        assert "Terms of service" in body
        assert version.number in body
        assert replaced.number in body
        assert "ada" in body
        assert version.published_at.strftime("%Y") in body

    def test_a_first_publication_names_no_replaced_version(self) -> None:
        replaced, version = publish_two()

        _subject, first_body = render_publication_email(version, None, SITE_URL)
        _subject, second_body = render_publication_email(version, replaced, SITE_URL)

        assert replaced.number not in first_body
        assert replaced.number in second_body

    def test_a_version_with_no_publisher_says_none_was_recorded(self) -> None:
        replaced, version = publish_two(publisher=None)

        _subject, body = render_publication_email(version, replaced, SITE_URL)

        assert version.publisher_display in body

    def test_the_body_carries_the_site_address_and_the_admin_page_for_the_version(
        self,
    ) -> None:
        replaced, version = publish_two()

        _subject, body = render_publication_email(
            version, replaced, "https://example.com/"
        )

        assert (
            f"https://example.com/admin/mvp_compliance/version/{version.pk}/change/"
            in body
        )

    def test_a_name_with_a_line_break_and_markup_gives_a_one_line_subject(
        self,
    ) -> None:
        name = 'Terms\r\nBcc: x@example.com <b>&"of" use</b>'
        replaced, version = publish_two(name=name)

        subject, body = render_publication_email(version, replaced, SITE_URL)

        assert "\n" not in subject
        assert "\r" not in subject
        assert 'Terms Bcc: x@example.com <b>&"of" use</b>' in subject
        assert name in body
        assert "&lt;" not in subject + body
        assert "&amp;" not in subject + body

    def test_a_project_template_at_the_same_path_replaces_the_packages(
        self, tmp_path
    ) -> None:
        directory = tmp_path / "mvp_compliance" / "email"
        directory.mkdir(parents=True)
        (directory / "version_published_subject.txt").write_text(
            "Ours: {{ version.document.name }}"
        )
        (directory / "version_published_body.txt").write_text(
            "Ours: {{ version.publisher_display }} at {{ admin_url }}"
        )
        templates = [{**settings.TEMPLATES[0], "DIRS": [tmp_path]}]
        replaced, version = publish_two()

        with override_settings(TEMPLATES=templates):
            subject, body = render_publication_email(version, replaced, SITE_URL)

        assert subject == "Ours: Terms of service"
        assert body.startswith("Ours: Unknown publisher at https://example.com/")

    def test_the_subject_and_body_render_in_the_active_language(self) -> None:
        replaced, version = publish_two(publisher=UserFactory(username="ada"))

        english_subject, english_body = render_publication_email(
            version, replaced, SITE_URL
        )
        with translation.override("de"):
            subject, body = render_publication_email(version, replaced, SITE_URL)

        assert subject != english_subject
        assert body != english_body
        assert version.number in subject
        assert "ada" in body
        assert replaced.number in body


def site_request():
    """A request to the site, so the email's addresses use its host."""
    return RequestFactory().get("/", HTTP_HOST="testserver")


@pytest.mark.django_db
@pytest.mark.urls(__name__)
class TestRenderNewVersionEmail:
    def test_returns_a_subject_a_text_body_and_an_html_body_and_sends_nothing(
        self,
    ) -> None:
        replaced, version = publish_two()

        subject, text, html = render_new_version_email(
            version, replaced, request=site_request()
        )

        assert "Terms of service" in subject
        assert "Terms of service" in text
        assert "Terms of service" in html
        assert mail.outbox == []

    def test_both_bodies_carry_the_summary_of_what_changed(self) -> None:
        document = DocumentFactory(name="Terms of service")
        VersionFactory(document=document, markdown="First wording").publish()
        version = VersionFactory(
            document=document,
            markdown="Second wording",
            summary="We now keep your data for one year.\nNothing else changed.",
        )
        version.publish()

        _subject, text, html = render_new_version_email(
            version, document.versions.get(number__lt=version.number), site_request()
        )

        assert "We now keep your data for one year.\nNothing else changed." in text
        assert "We now keep your data for one year.<br>Nothing else changed." in html

    def test_a_version_without_a_summary_has_no_section_about_what_changed(
        self,
    ) -> None:
        replaced, version = publish_two()

        _subject, text, html = render_new_version_email(
            version, replaced, site_request()
        )

        assert "What changed" not in text
        assert "What changed" not in html

    def test_both_bodies_link_to_the_document_and_the_comparison_in_full(
        self,
    ) -> None:
        replaced, version = publish_two()
        document_url = f"http://testserver/legal/{version.document.slug}/"
        comparison_url = (
            f"{document_url}compare/?from={replaced.number}&to={version.number}"
        )

        _subject, text, html = render_new_version_email(
            version, replaced, site_request()
        )

        assert document_url in text
        assert comparison_url in text
        assert f'href="{document_url}"' in html
        assert f'href="{comparison_url.replace("&", "&amp;")}"' in html

    def test_a_first_version_links_to_the_document_and_offers_no_comparison(
        self,
    ) -> None:
        version = VersionFactory(document=DocumentFactory(slug="terms"))
        version.publish()

        _subject, text, html = render_new_version_email(version, None, site_request())

        assert "http://testserver/legal/terms/" in text
        assert 'href="http://testserver/legal/terms/"' in html
        assert "/compare/" not in text + html

    def test_the_html_body_is_drawn_in_the_django_mvp_email_layout(self) -> None:
        replaced, version = publish_two()

        _subject, _text, html = render_new_version_email(
            version, replaced, site_request()
        )

        assert html.lstrip().startswith("<!DOCTYPE html>")
        assert "mvp-email-card" in html

    def test_the_email_names_nobody_who_published_the_version(self) -> None:
        replaced, version = publish_two(publisher=UserFactory(username="ada"))

        subject, text, html = render_new_version_email(
            version, replaced, site_request()
        )

        assert "ada" not in subject + text + html

    def test_a_name_with_a_line_break_and_markup_is_escaped_only_in_the_html(
        self,
    ) -> None:
        name = 'Terms\r\nBcc: x@example.com <b>&"of" use</b>'
        replaced, version = publish_two(name=name)

        subject, text, html = render_new_version_email(
            version, replaced, site_request()
        )

        assert "\n" not in subject
        assert "\r" not in subject
        assert name in text
        assert "<b>&" not in html
        assert "&lt;b&gt;&amp;" in html

    def test_project_templates_at_the_same_paths_replace_the_packages(
        self, tmp_path
    ) -> None:
        directory = tmp_path / "mvp_compliance" / "email"
        directory.mkdir(parents=True)
        (directory / "new_version_subject.txt").write_text(
            "Ours: {{ version.document.name }}"
        )
        (directory / "new_version_message.txt").write_text("Ours: {{ document_path }}")
        (directory / "new_version_message.html").write_text(
            "<p>Ours: {{ comparison_path }}</p>"
        )
        templates = [{**settings.TEMPLATES[0], "DIRS": [tmp_path]}]
        replaced, version = publish_two()

        with override_settings(TEMPLATES=templates):
            subject, text, html = render_new_version_email(
                version, replaced, site_request()
            )

        slug = version.document.slug
        assert subject == "Ours: Terms of service"
        assert text == f"Ours: /legal/{slug}/"
        assert html == (
            f"<p>Ours: /legal/{slug}/compare/"
            f"?from={replaced.number}&amp;to={version.number}</p>"
        )

    def test_the_email_renders_in_the_active_language(self) -> None:
        replaced, version = publish_two()

        english = render_new_version_email(version, replaced, site_request())
        with translation.override("de"):
            german = render_new_version_email(version, replaced, site_request())

        for english_part, german_part in zip(english, german, strict=True):
            assert german_part != english_part
            assert "Terms of service" in german_part


class TestEmailCatalog:
    def test_every_email_string_is_in_the_english_catalog(self) -> None:
        template_strings = email_template_strings()
        assert len(template_strings) >= 6

        # catalog_entries() reads the file as written, so a quote is still escaped.
        catalog_msgids = {
            msgid.replace('\\"', '"') for msgid, _msgstr in catalog_entries() if msgid
        }

        assert template_strings - catalog_msgids == set()


@pytest.mark.django_db
@pytest.mark.urls(__name__)
class TestEmailsWithoutARequestOrAPublisher:
    def test_the_users_email_takes_its_links_from_the_current_site(self) -> None:
        from types import SimpleNamespace
        from unittest.mock import patch

        from mvp.templatetags.mvp_email import EmailSite

        replaced, version = publish_two()
        site = SimpleNamespace(domain="legal.example", name="Example", pk=1)

        with patch.object(EmailSite, "current", return_value=site):
            _subject, _text, html = render_new_version_email(version, replaced)

        links = re.findall(r'href="(https?://[^"]+)"', html)
        assert any(link.startswith("https://legal.example/") for link in links)
        assert not any("testserver" in link for link in links)

    def test_the_staff_email_reads_differently_once_the_publishers_account_is_gone(
        self,
    ) -> None:
        publisher = UserFactory(username="ada")
        replaced, version = publish_two(publisher=publisher)
        _subject, with_account = render_publication_email(version, replaced, SITE_URL)

        publisher.delete()
        version.refresh_from_db()
        _subject, removed = render_publication_email(version, replaced, SITE_URL)

        assert "ada" in with_account
        assert "ada" not in removed
        assert version.publisher_display in removed
