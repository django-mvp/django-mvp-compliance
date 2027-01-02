"""Kinds of record the tests declare, by dotted path, in the setting."""

from datetime import datetime

from django.contrib.auth import get_user_model
from django.db import transaction

from mvp_compliance.personal_data import PersonalData, PersonalDataSection
from tests.models import Note, Pin, Topic


class Notes(PersonalData):
    """A model, five fields and a queryset in title order."""

    heading = "Your notes"
    description = "Every note you wrote."
    model = Note
    fields = ["title", "status", "topic", "summary", "attachment"]

    def get_queryset(self, user):
        return Note.objects.filter(owner=user).order_by("title")


class Prefetching(Notes):
    """A kind whose queryset prefetches the relation it lists."""

    def get_queryset(self, user):
        return super().get_queryset(user).prefetch_related("topic")


class TitlesOnly(Notes):
    """A kind that lists no relation."""

    fields = ["title"]


class OwnTemplate(Notes):
    """A kind that draws itself in the readable copy."""

    template_name = "tests/notes_copy.html"


class BrokenTemplate(Notes):
    """A kind whose own template raises while it is drawn."""

    template_name = "tests/broken_copy.html"


class Failing(PersonalData):
    """A kind that cannot read its records."""

    heading = "Unreadable"

    def collect(self, user):
        raise RuntimeError("the records cannot be read")


class Bare(PersonalData):
    """A kind that never says whose rows are whose."""

    model = Note
    fields = ["title"]


class Custom(PersonalData):
    """A kind whose data is not one queryset."""

    heading = "Greeting"

    def collect(self, user):
        return PersonalDataSection(
            key=self.key,
            heading=self.heading,
            columns=(("greeting", "Greeting"),),
            rows=((f"Hello, {user.get_username()}",),),
        )


class MissingField(PersonalData):
    """A kind that lists a field its model does not have."""

    model = Note
    fields = ["title", "nickname"]

    def get_queryset(self, user):
        return Note.objects.filter(owner=user)


class TwoFiles(Notes):
    """A kind with two file fields, which a record can fill with same-named files."""

    fields = ["title", "attachment", "cover"]


class Undumpable(PersonalData):
    """A kind whose own code hands back a value the data file cannot hold."""

    heading = "Raw"

    def collect(self, user):
        return PersonalDataSection(
            key=self.key,
            heading=self.heading,
            columns=(("raw", "Raw"),),
            rows=((b"\x00\x01",),),
        )


class Agreements(Custom):
    """A kind whose key is the one the package's own section has."""


class NotAKind:
    """A class a project could name by mistake."""


class DeletesNotes(Notes):
    """A kind that says its rows are deleted with the queryset."""

    erasure = PersonalData.DELETE


class WithAccount(Notes):
    """A kind whose rows go with the account itself."""

    erasure = PersonalData.WITH_ACCOUNT


class Erases(Notes):
    """A kind that does its own erasing and records that it did."""

    erased: list = []  # emptied before each test in conftest.py

    def erase(self, user):
        self.erased.append(user.pk)


class ErasesAgain(Erases):
    """A subclass of a kind that overrides ``erase``, which inherits it."""


class StillSilent(Notes):
    """A subclass of a silent kind, which still says nothing."""


class NeitherConstant(Notes):
    """A kind whose erasure is neither constant."""

    erasure = "wipe"


class Refuses(Notes):
    """A kind whose own erasing fails."""

    def erase(self, user):
        raise RuntimeError("the records cannot be erased")


class FailsAfterCommit(Notes):
    """A kind whose own after-commit step fails, once the deletion is done."""

    def erase(self, user):
        def fail():
            raise OSError("the file could not be removed")

        transaction.on_commit(fail)


class ListsGroups(PersonalData):
    """A kind that lists a many-to-many field, which has no one value to write."""

    model = get_user_model()
    fields = ["username", "groups"]

    def get_queryset(self, user):
        return get_user_model().objects.filter(pk=user.pk)


class ListsReverseRelation(PersonalData):
    """A kind that lists a reverse relation, which its model has no column for."""

    model = Topic
    fields = ["name", "note"]

    def get_queryset(self, user):
        return Topic.objects.all()


class DeletesWithNoRows(PersonalData):
    """A kind whose erasure is ``DELETE`` and that never says whose rows are whose."""

    collect = Custom.collect
    erasure = PersonalData.DELETE


class OddKey(Notes):
    """A kind whose key would be a folder inside the zip."""

    key = "../notes"


class CannotBeCreated(Notes):
    """A kind that fails when it is created."""

    def __init__(self):
        raise RuntimeError("no way")


class WithAccountNoCascade(Notes):
    """A kind deleted with the account over a model that does not cascade from it."""

    model = Pin
    fields = ["id"]
    erasure = PersonalData.WITH_ACCOUNT

    def get_queryset(self, user):
        return Pin.objects.filter(owner=user)


class UserProfile(PersonalData):
    """A kind whose model is the user model, which goes with the account."""

    model = get_user_model()
    fields = ["username"]
    erasure = PersonalData.WITH_ACCOUNT

    def get_queryset(self, user):
        return get_user_model().objects.filter(pk=user.pk)


class ShortRows(PersonalData):
    """A kind whose rows hold fewer values than its columns."""

    def collect(self, user):
        return PersonalDataSection(
            key=self.key,
            heading="Short",
            columns=(("a", "A"), ("b", "B")),
            rows=((1,),),
        )


class ReturnsNothing(PersonalData):
    """A kind whose ``collect()`` hands back no section."""

    def collect(self, user):
        return None


class Dated(PersonalData):
    """A kind holding a datetime that carries no time zone."""

    def collect(self, user):
        return PersonalDataSection(
            key=self.key,
            heading="Dated",
            columns=(("at", "At"),),
            rows=((datetime(2026, 5, 1, 12, 0),),),
        )


class Single(Notes):
    """A kind a person has one record of."""

    single = True


class OwnKey(Notes):
    """A kind that names its own key."""

    key = "own-key"


class Converts(Notes):
    """A kind that converts a value before it is written."""

    fields = ["title"]

    def get_value(self, record, field):
        return record.title.upper()
