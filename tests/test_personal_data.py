"""Tests for mvp_compliance.personal_data."""

import io
import json
import re
import zipfile
from datetime import UTC, datetime, timedelta
from html.parser import HTMLParser
from pathlib import Path
from unittest import mock

import pytest
from django.core.files.base import ContentFile
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone, translation
from django.utils.functional import Promise
from django.utils.module_loading import import_string

from mvp_compliance import personal_data
from mvp_compliance.models import Acceptance
from mvp_compliance.personal_data import (
    AgreementsPersonalData,
    CopiedFile,
    PersonalDataCopy,
    PersonalDataSection,
    Shown,
    deletion_offered,
    get_personal_data,
    kind_path,
)
from tests.factories import (
    AcceptanceFactory,
    NoteFactory,
    TopicFactory,
    UserFactory,
    VersionFactory,
)
from tests.kinds import (
    Bare,
    Custom,
    DeletesNotes,
    Erases,
    ErasesAgain,
    Notes,
    Prefetching,
    StillSilent,
    TitlesOnly,
    WithAccount,
)
from tests.models import Note
from tests.wordings import NOTICE, agreed_in_german, put_live_at


@pytest.fixture
def media_root(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    return tmp_path


def column(section, name):
    """The values of one column of ``section``, in row order."""
    names = [column_name for column_name, _label in section.columns]
    return [row[names.index(name)] for row in section.rows]


@pytest.mark.django_db
class TestCollect:
    def test_it_collects_that_users_rows_only_in_queryset_order(self, user):
        NoteFactory(owner=user, title="Second")
        NoteFactory(owner=user, title="First")
        NoteFactory(owner=UserFactory(), title="Somebody else's")

        section = Notes().collect(user)

        assert column(section, "title") == ["First", "Second"]

    def test_a_relation_is_read_in_the_same_queries_whatever_the_number_of_rows(
        self, user
    ):
        def queries_for(count):
            Note.objects.filter(owner=user).delete()
            for _ in range(count):
                NoteFactory(owner=user, topic=TopicFactory())
            with CaptureQueriesContext(connection) as captured:
                Notes().collect(user)
            return len(captured)

        queries_for(1)

        assert queries_for(3) == queries_for(1)

    def test_a_queryset_that_prefetches_is_read_as_it_is(self, user):
        NoteFactory(owner=user, title="Heron", topic=TopicFactory(name="Birds"))

        section = Prefetching().collect(user)

        assert column(section, "title") == ["Heron"]

    def test_a_kind_listing_no_relation_joins_none(self, user):
        NoteFactory(owner=user)

        with CaptureQueriesContext(connection) as captured:
            TitlesOnly().collect(user)

        assert "JOIN" not in captured[0]["sql"]

    def test_the_section_carries_the_kinds_own_description_of_itself(self, user):
        kind = Notes()

        section = kind.collect(user)

        assert section.key == kind.key
        assert section.heading == kind.heading
        assert section.description == kind.description
        assert section.single is kind.single
        assert section.template_name == kind.template_name

    def test_the_key_is_the_class_name_in_lower_case(self):
        assert Notes().key == "notes"

    def test_the_columns_are_the_declared_fields_in_order(self, user):
        section = Notes().collect(user)

        assert [name for name, _label in section.columns] == Notes.fields

    def test_a_label_is_the_fields_verbose_name_translated_when_it_is_read(self, user):
        section = Notes().collect(user)
        labels = dict(section.columns)

        with translation.override("de"):
            assert str(labels["title"]) == "Titel"
        with translation.override("en"):
            assert str(labels["title"]) == "Title"

    def test_a_label_is_kept_lazy(self, user):
        section = Notes().collect(user)

        assert all(isinstance(label, Promise) for _name, label in section.columns)

    def test_a_field_with_choices_yields_its_stored_value_and_display_text(self, user):
        NoteFactory(owner=user, status=Note.Status.SHARED)

        section = Notes().collect(user)

        assert column(section, "status") == [
            Shown(Note.Status.SHARED.value, Note.Status.SHARED.label)
        ]

    def test_a_relation_yields_its_key_and_its_str(self, user):
        topic = TopicFactory(name="Fieldwork")
        NoteFactory(owner=user, topic=topic)

        section = Notes().collect(user)

        assert column(section, "topic") == [Shown(topic.pk, str(topic))]

    def test_an_empty_value_yields_none(self, user):
        NoteFactory(owner=user, topic=None, summary="")

        section = Notes().collect(user)

        assert column(section, "topic") == [None]
        assert column(section, "summary") == [None]

    def test_any_other_value_is_yielded_as_stored(self, user):
        NoteFactory(owner=user, summary="Soil samples, plot 4")

        section = Notes().collect(user)

        assert column(section, "summary") == ["Soil samples, plot 4"]

    def test_a_file_field_with_a_file_yields_a_copied_file(self, user, media_root):
        note = NoteFactory(
            owner=user, attachment=ContentFile(b"readings", name="readings.txt")
        )

        section = Notes().collect(user)

        (copied,) = column(section, "attachment")
        assert isinstance(copied, CopiedFile)
        assert copied.name == note.attachment.name.rsplit("/", 1)[-1]
        assert copied.path == f"files/notes/{note.pk}/attachment/{copied.name}"
        assert copied.field_file.name == note.attachment.name

    def test_two_records_with_same_named_files_get_distinct_paths(
        self, user, media_root
    ):
        first = NoteFactory(owner=user, attachment=ContentFile(b"1", name="same.txt"))
        second = NoteFactory(owner=user, attachment=ContentFile(b"2", name="same.txt"))

        section = Notes().collect(user)

        paths = [copied.path for copied in column(section, "attachment")]
        assert len(set(paths)) == 2
        assert {
            f"files/notes/{first.pk}/attachment/",
            f"files/notes/{second.pk}/attachment/",
        } == {path.rsplit("/", 1)[0] + "/" for path in paths}

    def test_an_empty_file_field_yields_none(self, user):
        NoteFactory(owner=user, attachment="")

        section = Notes().collect(user)

        assert column(section, "attachment") == [None]

    def test_a_kind_that_does_not_say_whose_rows_to_read_is_refused(self, user):
        with pytest.raises(NotImplementedError):
            Bare().collect(user)

    def test_a_kind_overriding_collect_returns_its_own_section(self, user):
        section = Custom().collect(user)

        assert isinstance(section, PersonalDataSection)
        assert section.key == "custom"
        assert column(section, "greeting") == [f"Hello, {user.get_username()}"]


class TestGetPersonalData:
    def test_it_is_none_when_the_project_declares_nothing(self):
        assert get_personal_data() is None

    def test_an_empty_declaration_is_an_empty_list_not_none(self, settings):
        settings.MVP_COMPLIANCE_PERSONAL_DATA = []

        assert get_personal_data() == []

    def test_it_returns_an_instance_of_each_declared_kind_in_order(self, settings):
        settings.MVP_COMPLIANCE_PERSONAL_DATA = [
            "tests.kinds.Custom",
            "tests.kinds.Notes",
        ]

        kinds = get_personal_data()

        assert [type(kind) for kind in kinds] == [Custom, Notes]


@pytest.mark.django_db
class TestErase:
    def test_delete_deletes_that_users_rows_and_nobody_elses(self, user):
        NoteFactory(owner=user)
        NoteFactory(owner=user)
        other = NoteFactory(owner=UserFactory())

        DeletesNotes().erase(user)

        assert list(Note.objects.all()) == [other]

    def test_with_account_deletes_nothing(self, user):
        NoteFactory(owner=user)

        WithAccount().erase(user)

        assert Note.objects.filter(owner=user).count() == 1

    def test_an_overridden_erase_is_the_one_called(self, user):
        Erases.erased.clear()

        Erases().erase(user)

        assert Erases.erased == [user.pk]

    def test_a_kind_saying_nothing_is_refused_naming_the_class(self, user):
        with pytest.raises(NotImplementedError, match="Notes"):
            Notes().erase(user)

    @pytest.mark.parametrize(
        ("kind", "says"),
        [
            (DeletesNotes, True),
            (WithAccount, True),
            (Erases, True),
            (ErasesAgain, True),
            (Notes, False),
            (StillSilent, False),
        ],
    )
    def test_a_kind_says_how_it_is_erased_when_it_sets_erasure_or_overrides_erase(
        self, kind, says
    ):
        assert kind().says_how_erased is says


class TestTheDeclarationIsReadOncePerProcess:
    def test_repeated_questions_import_each_kind_once(self, settings):
        settings.MVP_COMPLIANCE_PERSONAL_DATA = [
            "tests.kinds.DeletesNotes",
            "tests.kinds.WithAccount",
        ]

        with mock.patch.object(
            personal_data, "import_string", wraps=import_string
        ) as importing:
            get_personal_data()
            deletion_offered()
            deletion_offered()

        assert importing.call_count == 2

    def test_a_changed_declaration_is_read_again(self, settings):
        settings.MVP_COMPLIANCE_PERSONAL_DATA = ["tests.kinds.Notes"]
        before = get_personal_data()
        settings.MVP_COMPLIANCE_PERSONAL_DATA = ["tests.kinds.Custom"]

        after = get_personal_data()

        assert [type(kind) for kind in before] == [Notes]
        assert [type(kind) for kind in after] == [Custom]

    def test_each_read_hands_out_new_instances(self, settings):
        settings.MVP_COMPLIANCE_PERSONAL_DATA = ["tests.kinds.Notes"]

        (first,) = get_personal_data()
        (second,) = get_personal_data()

        assert first is not second

    def test_a_kind_that_cannot_be_loaded_is_logged(self, settings, caplog):
        personal_data.logged_failures.clear()
        settings.MVP_COMPLIANCE_PERSONAL_DATA = ["tests.nowhere.Notes"]

        offered = deletion_offered()

        assert offered is False
        assert "cannot be loaded" in caplog.text


class TestKindPath:
    def test_it_is_the_module_and_qualified_name(self):
        assert kind_path(Notes()) == "tests.kinds.Notes"


class TestDeletionOffered:
    def test_it_is_false_while_the_project_declares_nothing(self):
        assert deletion_offered() is False

    def test_it_is_false_for_an_empty_declaration(self, settings):
        settings.MVP_COMPLIANCE_PERSONAL_DATA = []

        assert deletion_offered() is False

    @pytest.mark.parametrize(
        "paths",
        [
            ["tests.kinds.Notes"],
            ["tests.kinds.Notes", "tests.kinds.StillSilent"],
            ["tests.kinds.DeletesNotes", "tests.kinds.Custom"],
            ["tests.kinds.DeletesNotes", "tests.kinds.Nothing"],
            ["tests.kinds.DeletesNotes", "tests.nowhere.Notes"],
            ["tests.kinds.DeletesNotes", "tests.broken_kinds.Notes"],
        ],
        ids=[
            "silent",
            "all silent",
            "mixed",
            "unknown class",
            "unimportable module",
            "module raising ImproperlyConfigured",
        ],
    )
    def test_it_is_false_unless_every_kind_can_be_imported_and_says_how(
        self, settings, paths
    ):
        settings.MVP_COMPLIANCE_PERSONAL_DATA = paths

        assert deletion_offered() is False

    def test_it_is_true_when_every_kind_says_how(self, settings):
        settings.MVP_COMPLIANCE_PERSONAL_DATA = [
            "tests.kinds.DeletesNotes",
            "tests.kinds.WithAccount",
            "tests.kinds.Erases",
        ]

        assert deletion_offered() is True

    def test_a_kind_module_that_cannot_be_imported_does_not_break_the_routes(
        self, declare
    ):
        declare("tests.broken_kinds.Notes")

        assert reverse("mvp_compliance:agree")


class CopyReader(HTMLParser):
    """Reads a copy's ``index.html``: each section's records, by ``data-`` hook."""

    VOID = {"br", "hr", "img", "input", "link", "meta"}

    def __init__(self, html):
        super().__init__()
        self.sections = {}
        self.own = {}
        self.section = None
        self.field = None
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "data-section" in attrs:
            self.section = attrs["data-section"]
            self.sections[self.section] = []
        if "data-record" in attrs:
            self.sections[self.section].append({})
        if "data-own-template" in attrs:
            self.own[attrs["data-own-template"]] = True
        if self.field is not None and tag not in self.VOID:
            self.field["depth"] += 1
        if "data-field" in attrs:
            self.field = {"name": attrs["data-field"], "depth": 1, "text": []}

    def handle_data(self, data):
        if self.field is not None:
            self.field["text"].append(data)

    def handle_endtag(self, tag):
        if self.field is None:
            return
        self.field["depth"] -= 1
        if self.field["depth"] == 0:
            text = "".join(self.field["text"]).strip()
            self.sections[self.section][-1][self.field["name"]] = text
            self.field = None


def open_copy(user, *paths, made_at=None):
    """Build a copy of what the kinds at ``paths`` and the agreements hold about ``user``."""
    kinds = [*(import_string(path)() for path in paths), AgreementsPersonalData()]
    copy = PersonalDataCopy(
        user,
        PersonalDataCopy.collect(user, kinds),
        made_at or timezone.now(),
        "The site",
        "light",
    )
    buffer = io.BytesIO()
    copy.write(buffer)
    return zipfile.ZipFile(buffer)


def data_of(archive):
    return json.loads(archive.read("data.json"))


def section_of(archive, key):
    (section,) = [s for s in data_of(archive)["sections"] if s["key"] == key]
    return section


@pytest.mark.django_db
class TestPersonalDataCopy:
    def test_a_copy_is_made_without_a_request_and_named_for_its_day(self, user):
        NoteFactory(owner=user)
        made_at = datetime(2027, 1, 2, 12, tzinfo=UTC)
        buffer = io.BytesIO()

        with mock.patch.object(timezone, "now", return_value=made_at):
            copy, file_name = PersonalDataCopy.make(
                user, [Notes(), AgreementsPersonalData()], buffer, "example.com"
            )

        assert file_name == "copy-of-your-data-2027-01-02.zip"
        assert [section.key for section in copy.sections] == ["notes"]
        assert "index.html" in zipfile.ZipFile(buffer).namelist()

    def test_the_archive_holds_the_readable_page_the_data_and_each_file_at_its_path(
        self, user, stored_files
    ):
        note = NoteFactory(
            owner=user, attachment=ContentFile(b"the bytes", name="report.txt")
        )

        archive = open_copy(user, "tests.kinds.Notes")

        path = f"files/notes/{note.pk}/attachment/report.txt"
        assert set(archive.namelist()) == {"index.html", "data.json", path}
        assert archive.read(path) == b"the bytes"

    def test_two_file_fields_of_one_record_with_the_same_name_are_both_kept(
        self, user, stored_files
    ):
        NoteFactory(
            owner=user,
            attachment=ContentFile(b"attached", name="report.txt"),
            cover=ContentFile(b"cover", name="report.txt"),
        )

        archive = open_copy(user, "tests.kinds.TwoFiles")

        held = sorted(
            archive.read(name)
            for name in archive.namelist()
            if name.startswith("files/")
        )
        assert held == [b"attached", b"cover"]

    def test_a_record_key_cannot_climb_out_of_its_folder(self, stored_files):
        record = Note(pk=None)
        record.pk = "../../outside"
        field_file = Note(attachment="notes/a.txt").attachment

        copied = Notes().get_copied_file(
            record, Note._meta.get_field("attachment"), field_file
        )

        assert ".." not in copied.path.split("/")
        assert copied.path.startswith("files/notes/")

    def test_two_files_with_the_same_name_are_both_kept(self, user, stored_files):
        first = NoteFactory(owner=user, attachment=ContentFile(b"one", name="a.txt"))
        second = NoteFactory(owner=user, attachment=ContentFile(b"two", name="a.txt"))

        archive = open_copy(user, "tests.kinds.Notes")

        held = {
            name.split("/")[2]: archive.read(name)
            for name in archive.namelist()
            if name.startswith("files/")
        }
        assert held == {str(first.pk): b"one", str(second.pk): b"two"}

    def test_the_data_holds_every_kind_in_declared_order_then_the_agreements(
        self, user
    ):
        NoteFactory(owner=user)
        version = VersionFactory()
        version.publish()
        AcceptanceFactory(user=user, version=version)
        archive = open_copy(user, "tests.kinds.Custom", "tests.kinds.Notes")

        keys = [section["key"] for section in data_of(archive)["sections"]]

        assert keys == ["custom", "notes", "agreements"]

    def test_the_data_says_when_it_was_made_and_for_whom(self, user):
        made_at = timezone.now().replace(microsecond=0)

        data = data_of(open_copy(user, "tests.kinds.Notes", made_at=made_at))

        assert data["made_at"] == made_at.isoformat().replace("+00:00", "Z")
        assert data["person"] == user.get_username()

    def test_each_record_is_keyed_by_the_field_name_and_a_file_is_its_path(
        self, user, stored_files
    ):
        topic = TopicFactory(name="Wildlife")
        note = NoteFactory(
            owner=user,
            title="Heron",
            topic=topic,
            attachment=ContentFile(b"x", name="heron.txt"),
        )

        section = section_of(open_copy(user, "tests.kinds.Notes"), "notes")

        (record,) = section["records"]
        assert record == {
            "title": "Heron",
            "status": Note.Status.DRAFT.value,
            "topic": topic.pk,
            "summary": None,
            "attachment": f"files/notes/{note.pk}/attachment/heron.txt",
        }
        assert list(section["fields"]) == Notes.fields

    def test_the_data_does_not_change_with_the_persons_language(self, user):
        NoteFactory(owner=user, status=Note.Status.SHARED)

        with translation.override("de"):
            german = section_of(open_copy(user, "tests.kinds.Notes"), "notes")
        english = section_of(open_copy(user, "tests.kinds.Notes"), "notes")

        assert german["records"] == english["records"]

    def test_the_readable_page_shows_the_display_text(self, user):
        NoteFactory(owner=user, status=Note.Status.SHARED)

        page = open_copy(user, "tests.kinds.Notes").read("index.html").decode()

        assert str(Note.Status.SHARED.label) in page

    def test_the_readable_page_holds_the_same_records_as_the_data(self, user):
        NoteFactory(owner=user, title="Second", summary="Later")
        NoteFactory(owner=user, title="First", summary="Earlier")
        archive = open_copy(user, "tests.kinds.Notes")

        read = CopyReader(archive.read("index.html").decode())

        # A choice is shown by its label and held by its stored value, so only
        # the plain text fields are compared one to one.
        shown = [
            {name: record[name] for name in ("title", "summary")}
            for record in read.sections["notes"]
        ]
        held = [
            {name: record[name] for name in ("title", "summary")}
            for record in section_of(archive, "notes")["records"]
        ]
        assert shown == held
        assert [record["title"] for record in held] == ["First", "Second"]

    def test_the_agreements_hold_each_acceptance_with_its_exact_wording(self, user):
        old = VersionFactory(markdown="Old *wording*")
        old.publish()
        AcceptanceFactory(user=user, version=old)
        new = VersionFactory(document=old.document, markdown="New wording")
        new.publish()
        AcceptanceFactory(user=user, version=new)
        old.refresh_from_db()
        new.refresh_from_db()
        archive = open_copy(user)

        records = section_of(archive, "agreements")["records"]
        page = archive.read("index.html").decode()

        assert {record["wording"] for record in records} == {old.html, new.html}
        assert {record["version"] for record in records} == {old.number, new.number}
        assert {record["document"] for record in records} == {old.document.name}
        assert all(record["accepted_at"] for record in records)
        assert old.html in page
        assert new.html in page
        assert len(CopyReader(page).sections["agreements"]) == 2

    def test_a_kind_the_person_has_none_of_is_left_out_of_both_parts(self, user):
        archive = open_copy(user, "tests.kinds.Notes", "tests.kinds.Custom")

        read = CopyReader(archive.read("index.html").decode())

        assert [section["key"] for section in data_of(archive)["sections"]] == [
            "custom"
        ]
        assert list(read.sections) == ["custom"]

    def test_a_person_who_has_agreed_to_something_gets_the_agreements(self, user):
        version = VersionFactory()
        version.publish()
        AcceptanceFactory(user=user, version=version)

        archive = open_copy(user, "tests.kinds.Notes")

        assert [section["key"] for section in data_of(archive)["sections"]] == [
            "agreements"
        ]

    def test_a_copy_holds_nothing_of_another_person(self, user, stored_files):
        other = UserFactory()
        NoteFactory(
            owner=other, title="Not yours", attachment=ContentFile(b"x", name="b.txt")
        )
        version = VersionFactory()
        version.publish()
        AcceptanceFactory(user=other, version=version)
        NoteFactory(owner=user, title="Yours")

        archive = open_copy(user, "tests.kinds.Notes")

        assert set(archive.namelist()) == {"index.html", "data.json"}
        assert "Not yours" not in archive.read("index.html").decode()
        assert "Not yours" not in archive.read("data.json").decode()
        assert [section["key"] for section in data_of(archive)["sections"]] == ["notes"]

    def test_a_kind_with_its_own_template_is_drawn_with_it_and_keeps_the_standard_data(
        self, user
    ):
        NoteFactory(owner=user, title="Heron")
        archive = open_copy(user, "tests.kinds.OwnTemplate")

        read = CopyReader(archive.read("index.html").decode())

        assert "owntemplate" in read.own
        assert section_of(archive, "owntemplate")["records"][0]["title"] == "Heron"

    def test_building_a_copy_writes_no_row(self, user):
        NoteFactory(owner=user)
        before = (Note.objects.count(), Acceptance.objects.count())

        open_copy(user, "tests.kinds.Notes")

        assert (Note.objects.count(), Acceptance.objects.count()) == before


def page_of(archive) -> str:
    return archive.read("index.html").decode()


@pytest.mark.django_db
class TestHowKindsAreDrawnAndNamed:
    def test_a_single_kind_is_drawn_as_pairs_and_a_list_kind_as_a_table(self, user):
        NoteFactory(owner=user)
        NoteFactory(owner=user)

        single = page_of(open_copy(user, "tests.kinds.Single"))
        several = page_of(open_copy(user, "tests.kinds.Notes"))

        single_section = single[single.index('data-section="single"') :]
        assert "<dl" in single_section.split("</section>")[0]
        several_section = several[several.index('data-section="notes"') :]
        assert "<table" in several_section.split("</section>")[0]

    def test_an_empty_value_is_a_dash_a_screen_reader_can_name(self, user):
        NoteFactory(owner=user, summary="")

        page = page_of(open_copy(user, "tests.kinds.Notes"))
        cell = re.search(r'data-field="summary">(.*?)</td>', page, re.S).group(1)

        assert 'aria-hidden="true">—<' in cell
        assert 'class="sr-only"' in cell

    def test_a_kind_that_sets_its_own_key_uses_it_everywhere(self, user, stored_files):
        note = NoteFactory(
            owner=user, attachment=ContentFile(b"bytes", name="report.txt")
        )

        archive = open_copy(user, "tests.kinds.OwnKey")

        assert 'id="own-key"' in page_of(archive)
        assert 'href="#own-key"' in page_of(archive)
        assert section_of(archive, "own-key")
        assert f"files/own-key/{note.pk}/attachment/report.txt" in archive.namelist()

    def test_a_converted_value_is_what_both_halves_of_the_copy_hold(self, user):
        NoteFactory(owner=user, title="quiet title")

        archive = open_copy(user, "tests.kinds.Converts")

        assert section_of(archive, "converts")["records"] == [{"title": "QUIET TITLE"}]
        assert "QUIET TITLE" in page_of(archive)

    def test_the_readable_page_carries_the_stylesheet_and_asks_for_nothing_outside(
        self, user
    ):
        from django.contrib.staticfiles import finders

        page = page_of(open_copy(user, "tests.kinds.Notes"))
        style = re.search(r"<style[^>]*>(.*?)</style>", page, re.S).group(1)

        assert (
            style.strip()
            == Path(finders.find("css/django-mvp.css")).read_text().strip()
        )
        assert not re.findall(r'(?:src|href)="(?:https?:)?//?[^#"]', page)

    def test_a_copy_that_holds_nothing_says_so_and_draws_no_contents(self, user):
        from mvp_compliance.personal_data import PersonalDataCopy

        copy = PersonalDataCopy(user, [], timezone.now(), "The site", "light")

        page = copy.get_page()

        assert "data-empty" in page
        assert "contents-heading" not in page


@pytest.mark.django_db
class TestAgreementsGivenOnATranslation:
    """A copy says which language the person read, the wording then and the notice."""

    TRANSLATED = ("language", "translated_wording", "translated_summary")

    @pytest.fixture(autouse=True)
    def agreed(self, site_languages, user):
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
        agreed_in_german(self.version, self.now - timedelta(days=5), user=user)
        self.user = user

    def names(self, section):
        return [column[0] for column in section.columns]

    def test_the_section_adds_the_four_columns_when_an_acceptance_holds_a_language(
        self,
    ):
        section = AgreementsPersonalData().collect(self.user)

        assert self.names(section) == [
            "document",
            "version",
            "accepted_at",
            "language",
            "translated_wording",
            "translated_summary",
            "translation_notice",
            "wording",
        ]
        assert column(section, "language") == [Shown("de", "German")]
        assert column(section, "translated_wording") == [self.first.html]
        assert column(section, "translated_summary") == ["Erste Zusammenfassung"]
        assert column(section, "translation_notice") == [NOTICE]

    def test_the_section_describes_what_is_held_including_the_language_and_notice(
        self,
    ):
        kind = AgreementsPersonalData()

        section = kind.collect(self.user)

        assert section.description == kind.description_with_language

    def test_the_address_and_the_language_are_both_described_when_both_are_held(
        self,
    ):
        version = VersionFactory()
        version.publish()
        AcceptanceFactory(user=self.user, version=version, ip_address="192.0.2.1")
        kind = AgreementsPersonalData()

        section = kind.collect(self.user)

        assert "ip_address" in self.names(section)
        assert section.description == kind.description_with_address_and_language

    def test_an_acceptance_on_the_original_beside_it_has_no_value_in_them(self):
        version = VersionFactory()
        version.publish()
        AcceptanceFactory(user=self.user, version=version)

        section = AgreementsPersonalData().collect(self.user)

        for name in (*self.TRANSLATED, "translation_notice"):
            assert column(section, name).count(None) == 1

    def test_the_data_holds_the_code_the_wording_and_the_notice_live_then(self):
        archive = open_copy(self.user)

        (record,) = section_of(archive, "agreements")["records"]

        assert record["language"] == "de"
        assert record["translated_wording"] == self.first.html
        assert record["translated_summary"] == "Erste Zusammenfassung"
        assert record["translation_notice"] == NOTICE

    def test_the_readable_page_draws_them_and_not_the_later_correction(self):
        archive = open_copy(self.user)

        page = page_of(archive)
        (record,) = CopyReader(page).sections["agreements"]

        assert self.first.html in page
        assert self.second.html not in page
        assert {*self.TRANSLATED, "translation_notice"} <= set(record)
        assert NOTICE in record["translation_notice"]

    def test_a_site_with_no_acceptance_holding_a_language_has_none_of_it(self, user):
        someone = UserFactory()
        version = VersionFactory()
        version.publish()
        AcceptanceFactory(user=someone, version=version)
        kind = AgreementsPersonalData()

        section = kind.collect(someone)
        (record,) = CopyReader(page_of(open_copy(someone))).sections["agreements"]

        assert self.names(section) == ["document", "version", "accepted_at", "wording"]
        assert section.description == kind.description
        assert set(record) == {"wording"}
