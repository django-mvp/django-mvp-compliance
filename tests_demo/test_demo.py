"""The demo starts, seeds and reaches the states its guide promises (FS-015)."""

from io import StringIO

import pytest
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.management import call_command
from django.urls import reverse

from mvp_compliance.models import Acceptance, Document, Version
from tests_demo.conftest import person

pytestmark = pytest.mark.django_db


def counts():
    """What seeding again must leave as it was.

    The accounts made for deleting are made afresh every run, and the records of
    the ones that went outlive them, so those are left out of the acceptances.
    """
    leaving = ("leaving.user", "leaving.nameless", "undeleted.user")
    return {
        "documents": Document.objects.count(),
        "versions": Version.objects.count(),
        "acceptances": Acceptance.objects.exclude(user__username__in=leaving)
        .filter(user__isnull=False)
        .count(),
        "accounts": get_user_model().objects.count(),
    }


def test_the_settings_pass_the_system_checks():
    call_command("check", stdout=StringIO())


def test_seeding_again_changes_nothing_but_the_passwords():
    before = counts()
    user = person("regular.user")
    user.set_password("changed")
    user.save()

    call_command("seed_demo", verbosity=0)

    assert counts() == before
    assert person("regular.user").check_password("password")


def test_the_accounts_the_guide_lists_are_asked_about_what_it_says():
    asked = {
        username: (
            Document.objects.outstanding_for(person(username)).count(),
            Document.objects.enforced_outstanding_for(person(username)).count(),
        )
        for username in ("regular.user", "veteran.user")
    }

    assert asked == {"regular.user": (5, 4), "veteran.user": (0, 0)}
    assert Acceptance.objects.for_person(person("veteran.user")).count() == 49


def test_the_documents_are_in_the_states_the_guide_lists():
    def document(name):
        return Document.objects.get(name=name)

    cookies = document("Cookie policy")
    assert cookies.versions.exists() and not cookies.versions.published().exists()
    assert not document("Acceptable use").versions.exists()
    delivery = document("Delivery information")
    assert delivery.kind == Document.Kind.NOTICE
    assert Acceptance.objects.filter(version__document=delivery).exists()
    rules = document("House rules")
    assert not rules.enforced
    assert rules.versions.current().get().publisher_display == "Account removed"
    assert document("Terms of use").versions.pending().exists()


def test_the_two_failures_fail(signed_in, client):
    unrecorded = person("unrecorded.user")
    signed_in("unrecorded.user")
    outstanding = list(Document.objects.outstanding_for(unrecorded))
    versions = [d.versions.current().get().pk for d in outstanding]

    response = client.post(
        reverse("mvp_compliance:agree"), {"agree": versions, "listed": versions}
    )

    assert response.context["failed"] is True
    assert Document.objects.outstanding_for(unrecorded).count() == len(outstanding)
    undeleted = person("undeleted.user")
    from mvp_compliance.deletion import delete_account
    from mvp_compliance.exceptions import AccountDeletionError
    from mvp_compliance.personal_data import get_personal_data

    with pytest.raises(AccountDeletionError):
        delete_account(undeleted, get_personal_data())
    assert type(undeleted).objects.filter(pk=undeleted.pk).exists()


@pytest.mark.parametrize(
    "username",
    [
        "monitoring.user",
        "support.user",
        "publisher.user",
        "translator.user",
        "editor.user",
    ],
)
def test_an_account_let_past_reaches_the_admin_without_agreeing(signed_in, username):
    client = signed_in(username)

    response = client.get("/admin/", follow=False)

    assert response.status_code != 302 or "/agree" not in response["Location"]


def test_publishing_emails_everyone_who_agreed_to_an_earlier_version(
    django_capture_on_commit_callbacks,
):
    privacy = Document.objects.get(name="Privacy policy")
    draft = Version.objects.create(document=privacy, markdown="A brand new wording.")
    mail.outbox.clear()

    with django_capture_on_commit_callbacks(execute=True):
        draft.publish(publisher=person("publisher.user"))

    assert len(mail.outbox) == 1
    assert person("acceptor.user").email in mail.outbox[0].bcc


def test_the_documentation_is_mounted_and_its_menu_leads_to_a_legal_document(client):
    call_command("build_docs", verbosity=0)

    root = client.get("/")
    document = client.get(reverse("mvp_compliance:document", args=["privacy-policy"]))

    assert root.status_code == 200
    assert document.status_code == 200
    assert 'href="/legal/privacy-policy/"' in root.content.decode()


def test_every_account_the_seed_makes_is_in_the_guide():
    from pathlib import Path

    from demo.management.commands import seed_demo

    guide = (
        Path(__file__).parent.parent / "docs" / "how-to" / "use-the-demo.md"
    ).read_text()
    emails = {
        *seed_demo.ACCOUNTS,
        *seed_demo.ACCEPTORS,
        *seed_demo.ASKED,
        seed_demo.LEAVING,
        seed_demo.LEAVING_NAMELESS,
        seed_demo.UNDELETED,
    }

    assert sorted(email for email in emails if email not in guide) == []
