"""Fill the demo database with accounts and documents in every state.

Idempotent: run it as often as you like. It exists so that the authoring
surface can be used rather than read about — every state the admin can put a
version in is reachable without anybody creating a row by hand.
"""

import os
from contextlib import contextmanager
from datetime import UTC, datetime
from unittest import mock

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.sites.models import Site
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.http import HttpRequest
from django.test import override_settings

from demo.models import Upload
from demo.personal_data import Uploads
from mvp_compliance.deletion import delete_account
from mvp_compliance.models import (
    Acceptance,
    Document,
    Translation,
    TranslationShown,
    Version,
)
from mvp_compliance.reading import ReaderLanguage, TranslationNotice

PASSWORD = "password"

DOCUMENT_WORK = [
    "view_document",
    "add_document",
    "change_document",
    "delete_document",
    "view_version",
    "add_version",
    "change_version",
    "delete_version",
]

#: email -> (is_staff, is_superuser, permission codenames on this package)
ACCOUNTS = {
    "regular.user@example.com": (False, False, []),
    "staff.user@example.com": (True, False, []),
    "super.user@example.com": (True, True, []),
    "editor.user@example.com": (True, False, DOCUMENT_WORK),
    "publisher.user@example.com": (True, False, [*DOCUMENT_WORK, "publish_version"]),
    # Holds the produce permission and nothing else, which is the point of it
    # being separate: fielding a request is a different job from writing a
    # document, and staff.user above holds neither.
    "disclosure.user@example.com": (True, False, ["produce_disclosure"]),
    # Translates and puts translations live, and can only read versions.
    "translator.user@example.com": (
        True,
        False,
        [
            "view_version",
            "view_translation",
            "add_translation",
            "change_translation",
            "publish_translation",
        ],
    ),
    # Named in demo/settings.py, so it is never stopped by the agreement check.
    "monitoring.user@example.com": (False, False, []),
    # Holds nothing itself: it is in the group below, which holds the permission
    # that lets an account past the agreement check.
    "support.user@example.com": (False, False, []),
}

#: The group that holds the permission to continue without accepting what is
#: enforced, and the account in it.
SUPPORT_GROUP = "Support"
SUPPORT_ACCOUNT = "support.user"

#: A name long enough to wrap, on a document with many versions.
COMMUNITY = (
    "Community guidelines for members, guests and organisations posting for them"
)

#: A document as old as the site, reworded three times a year.
MEMBERSHIP = "Membership terms"
MEMBERSHIP_DAYS = [
    (year, month, 3) for year in range(2013, 2026) for month in (2, 6, 10)
] + [(2026, 2, 3)]


def numbers(days):
    """The number each publication day gives its version: the year and its place in it."""
    seen: dict[int, int] = {}
    for year, _month, _day in days:
        seen[year] = seen.get(year, 0) + 1
        yield f"{year}.{seen[year]}"


#: The people the demo holds acceptances for, so every state a page can be in
#: is reachable. Each line is a document, the number of the version accepted
#: and the day it was accepted. regular.user holds none at all.
ACCEPTORS = {
    # Everything accepted is in force, with an earlier version under one.
    "acceptor.user@example.com": [
        ("Privacy policy", "2025.1", (2025, 3, 12)),
        ("Terms of use", "2025.1", (2025, 3, 12)),
        ("Privacy policy", "2026.1", (2026, 6, 5)),
    ],
    # One document, one version.
    "newcomer.user@example.com": [
        ("Terms of use", "2025.1", (2026, 9, 22)),
    ],
    # Accepted the privacy policy before it was reworded and nothing since.
    "returning.user@example.com": [
        ("Privacy policy", "2025.1", (2025, 4, 2)),
        ("Terms of use", "2025.1", (2025, 4, 2)),
    ],
    # A long history: many versions of one document with one never accepted
    # and the newest not accepted yet, and a document that was made a notice
    # after it was accepted.
    "longstanding.user@example.com": [
        (COMMUNITY, "2024.1", (2024, 2, 6)),
        (COMMUNITY, "2024.2", (2024, 11, 20)),
        (COMMUNITY, "2026.1", (2026, 2, 10)),
        ("Privacy policy", "2025.1", (2025, 3, 11)),
        ("Privacy policy", "2026.1", (2026, 6, 3)),
        ("Terms of use", "2025.1", (2025, 3, 11)),
        ("House rules", "2025.1", (2025, 9, 3)),
        ("Delivery information", "2025.1", (2025, 3, 11)),
    ],
    # On the site since it opened: every version of a document reworded forty
    # times, and everything else there is to agree to.
    "veteran.user@example.com": [
        *[
            (MEMBERSHIP, number, (year, month, day + 1))
            for number, (year, month, day) in zip(
                numbers(MEMBERSHIP_DAYS), MEMBERSHIP_DAYS, strict=True
            )
        ],
        (COMMUNITY, "2024.1", (2024, 2, 6)),
        (COMMUNITY, "2024.2", (2024, 11, 20)),
        (COMMUNITY, "2025.1", (2025, 7, 2)),
        (COMMUNITY, "2026.1", (2026, 2, 10)),
        (COMMUNITY, "2026.2", (2026, 9, 15)),
        ("Privacy policy", "2025.1", (2025, 3, 11)),
        ("Privacy policy", "2026.1", (2026, 6, 3)),
        ("Terms of use", "2025.1", (2025, 3, 11)),
        ("House rules", "2025.1", (2025, 9, 3)),
    ],
}

#: Acceptances given on a page shown in German, recorded once the German wording
#: is live. Each line is a document, the number of the version accepted and the
#: day. The privacy policy's German wording went live on 20 June 2026 and was
#: corrected on 14 July, so an acceptance between the two was given on the
#: wording before the correction.
ACCEPTED_IN_GERMAN = {
    "newcomer.user@example.com": [("Privacy policy", "2026.1", (2026, 7, 1))],
}

#: The people the page that asks is looked at with, beside the ones above.
#: Each line is a document and the number of the version accepted. Recorded on
#: every run, which is safe: accepting the same version twice leaves one record.
#: Already reachable with the accounts above: regular.user has every document
#: outstanding, returning.user four, longstanding.user two, veteran.user none.
ASKED = {
    # One document outstanding, an earlier version of which they agreed to.
    "one-document.user@example.com": [
        ("Privacy policy", "2025.1"),
        ("Terms of use", "2025.1"),
        ("House rules", "2025.1"),
        (COMMUNITY, "2026.2"),
        (MEMBERSHIP, "2026.1"),
    ],
    # One document that holds them up and one that does not, side by side:
    # House rules is not enforced.
    "optional.user@example.com": [
        ("Privacy policy", "2025.1"),
        ("Terms of use", "2025.1"),
        (COMMUNITY, "2026.2"),
        (MEMBERSHIP, "2026.1"),
    ],
    # Only the optional document outstanding.
    "optional-only.user@example.com": [
        ("Privacy policy", "2026.1"),
        ("Terms of use", "2025.1"),
        (COMMUNITY, "2026.2"),
        (MEMBERSHIP, "2026.1"),
    ],
    # Accepted the first version of the community guidelines and every other
    # document in force: their one row shows what changed in each version since,
    # newest first, with the version published without a summary left out.
    "behind.user@example.com": [
        ("Privacy policy", "2026.1"),
        ("Terms of use", "2025.1"),
        ("House rules", "2025.1"),
        (COMMUNITY, "2024.1"),
        (MEMBERSHIP, "2026.1"),
    ],
    # The account that may only produce what is held about a person, with
    # everything in force agreed so the site-wide check lets it reach the
    # admin: its staff page shows each version as plain text, not a link.
    "disclosure.user@example.com": [
        ("Privacy policy", "2026.1"),
        ("Terms of use", "2025.1"),
        ("House rules", "2025.1"),
        (COMMUNITY, "2026.2"),
        (MEMBERSHIP, "2026.1"),
    ],
    # Agreed to early versions of two documents and nothing since, so the page
    # that asks offers a comparison for those two and none for the rest.
    "lapsed.user@example.com": [
        (COMMUNITY, "2024.1"),
        (MEMBERSHIP, "2014.1"),
    ],
    # Two outstanding, and the write always fails: the demo's own view refuses
    # to store an acceptance for this account, so the failure can be looked at.
    "unrecorded.user@example.com": [
        ("House rules", "2025.1"),
        (COMMUNITY, "2026.2"),
        (MEMBERSHIP, "2026.1"),
    ],
}

#: account -> (title, licence, day uploaded, file name and text; None for no file).
#: Two of veteran.user's files share a name, and one upload has no file.
UPLOADS = {
    "veteran.user": [
        (
            "Garden survey",
            Upload.Licence.CC_BY,
            (2025, 5, 4),
            ("notes.txt", "Beds 1 to 4 were surveyed in May.\n"),
        ),
        (
            "Pond survey",
            Upload.Licence.CC_BY,
            (2025, 8, 19),
            ("notes.txt", "The pond held three frogs.\n"),
        ),
        (
            "Seed list",
            Upload.Licence.PRIVATE,
            (2026, 1, 12),
            ("seeds.csv", "name,count\nfoxglove,40\nlupin,25\n"),
        ),
        ("Walking route", Upload.Licence.CC0, (2026, 3, 30), None),
    ],
    "regular.user": [
        (
            "Holiday plan",
            Upload.Licence.PRIVATE,
            (2026, 7, 2),
            ("plan.txt", "Three days by the sea.\n"),
        ),
    ],
}

#: The account to delete on the page for deleting an account, so the walkthrough
#: never costs the standard ones. Recreated on every run.
LEAVING = "leaving.user@example.com"
#: Deleted the same way, with no email address, so it types its username.
LEAVING_NAMELESS = "leaving.nameless@example.com"
#: An account the demo refuses to delete, so the failure can be looked at.
UNDELETED = "undeleted.user@example.com"

#: Someone whose account is closed and whose records outlived it, which is the
#: ordinary case for a request and the one that cannot be asked for by an
#: email address, because there is no account left to carry one.
DEPARTED = "departed.user@example.com"

#: Someone who published a version and whose account was removed afterwards,
#: so a version that says its publisher's account is gone is reachable.
DEPARTED_PUBLISHER = "departed-publisher.user@example.com"

#: document name -> the slug its address is made from
SLUGS = {
    "Privacy policy": "privacy-policy",
    "Terms of use": "terms-of-use",
    "Cookie policy": "cookie-policy",
    "Acceptable use": "acceptable-use",
    "House rules": "house-rules",
    "Impressum": "impressum",
    COMMUNITY: "community-guidelines",
    MEMBERSHIP: "membership-terms",
    "Delivery information": "delivery-information",
    "Accessibility statement": "accessibility-statement",
    "Open source licences": "open-source-licences",
}

PRIVACY = """\
## What we collect

We collect the address you sign in with, and nothing else you have not given us
deliberately.

## Who reads it

Nobody outside this site. We do not sell it, and we do not pass it to anyone who
would.

## Asking us to stop

Write to us and we will remove what we hold. There is no form to fill in.
"""

PRIVACY_NEXT = """\
## What we collect

We collect the address you sign in with, the pages you visit while signed in,
and nothing else you have not given us deliberately.

## Who reads it

Nobody outside this site. We do not sell it, and we do not pass it to anyone who
would.

## How long we keep it

Until you ask us to stop, and for a year afterwards so we can show you what we
held.

## Asking us to stop

Write to us and we will remove what we hold. There is no form to fill in.
"""

PRIVACY_NEXT_SUMMARY = (
    "We now record the pages you visit while signed in, and say how long we keep "
    "what we hold."
)

TERMS = """\
## Using this site

Use it for what it is for. Do not try to break it, and do not use it to reach
somebody else's account.

## What we promise

The site will be here, and it will do what it says. We do not promise it will
never be down.

## Ending it

You can close your account whenever you like. We can close it too, if you do
something on the list above.
"""

COOKIES = """\
## What a cookie does here

One cookie keeps you signed in. Another remembers what you chose the last time
you were asked about cookies.

## The ones you can turn off

Anything that measures how the site is used. Turning them off costs you nothing.
"""


HOUSE_RULES = """\
## Be decent

Treat the people here the way you would want to be treated.

## Stay on topic

Keep each thread to what it started about.
"""

PRIVACY_DE = """\
## Welche Daten wir {wort}

Wir {wort} Ihre E-Mail-Adresse und die Angaben, die Sie uns selbst geben.

## Wie lange wir sie aufbewahren

So lange Ihr Konto besteht, und danach nicht länger als nötig.
"""

PRIVACY_NEXT_SUMMARY_DE = "Wir sagen jetzt, wie lange wir Ihre Daten aufbewahren."

TERMS_NEXT = """\
## Using this site

Use it for what it is for. Do not try to break it, and do not use it to reach
somebody else's account.

## What we promise

The site will be here, and it will do what it says. We tell you before a planned
outage.
"""

TERMS_NEXT_DE = """\
## Die Nutzung dieser Website

Nutzen Sie sie für ihren Zweck. Versuchen Sie nicht, sie zu stören, und nutzen
Sie sie nicht, um auf das Konto eines anderen zuzugreifen.

## Was wir versprechen

Die Website ist da und tut, was sie sagt. Geplante Ausfälle kündigen wir vorher an.
"""

TERMS_NEXT_FR = """\
## Utiliser ce site

Utilisez-le pour ce à quoi il sert.
"""

IMPRESSUM_DE = """\
## Angaben gemäß § 5 DDG

Beispiel GmbH, Musterstraße 1, 10115 Berlin.
"""

IMPRESSUM_ES = """\
## Información legal

Beispiel GmbH, Musterstraße 1, 10115 Berlín.
"""

IMPRESSUM = """\
## Publisher

Example Site GmbH, Musterstrasse 1, 10115 Berlin.

## Contact

Write to hello@example.com.
"""


COMMUNITY_WORDING = """\
## Who this covers

Members, guests, and anyone posting for an organisation.

## What we ask

Be accurate, be civil, and say who you are posting for.

## Revision {revision}

This is the wording as revised for the {revision} time.
"""

#: What changed in the second, fourth and fifth community guidelines. The first
#: and third were published without a summary. The fourth runs over two lines.
COMMUNITY_SUMMARIES = [
    "Organisations posting for members now say who they post for.",
    "Guests are covered for the first time.\nThe section on accuracy is shorter.",
    "We now ask you to say who you are posting for in every post, not only the first.",
]

MEMBERSHIP_WORDING = """\
## Joining

Anyone may join. Membership runs for a year and renews until you end it.

## Revision {revision}

This is revision {revision} of these terms.
"""

DELIVERY = """\
## Where we deliver

Anywhere in Germany, within three working days.
"""


#: Three versions of a notice, for comparing: a word changed in a long
#: paragraph, a list item added, a link changed, a paragraph removed and one
#: moved (FS-005).
ACCESSIBILITY = """\
## How accessible this site is

We want as many people as possible to be able to use this site. You should be
able to change colours, contrast levels and fonts, zoom in up to 300% without
the text spilling off the screen, and navigate most of the site using just a
keyboard. We have also made the text as simple as we can to understand.

## What is not yet accessible

- some older documents are scanned and cannot be read by a screen reader
- the map on the contact page cannot be used with a keyboard

## Reporting a problem

Email [access@example.com](mailto:access@example.com) and we will reply within
ten working days.

## Our testing

We last tested the site in March 2025.
"""

ACCESSIBILITY_NEXT = """\
## How accessible this site is

We want as many people as possible to be able to use this site. You should be
able to change colours, contrast levels and fonts, zoom in up to 400% without
the text spilling off the screen, and navigate the whole site using just a
keyboard. We have also made the text as simple as we can to understand.

## What is not yet accessible

- some older documents are scanned and cannot be read by a screen reader
- the map on the contact page cannot be used with a keyboard
- videos published before 2024 have no captions

## Reporting a problem

Use the [accessibility form](https://example.com/access) and we will reply within
five working days.

## Our testing

We last tested the site in January 2026.
"""

ACCESSIBILITY_LATEST = """\
## Our testing

We last tested the site in September 2026, with people who use screen readers.

## How accessible this site is

We want as many people as possible to be able to use this site. You should be
able to change colours, contrast levels and fonts, zoom in up to 400% without
the text spilling off the screen, and navigate the whole site using just a
keyboard. We have also made the text as simple as we can to understand.

## What is not yet accessible

- videos published before 2024 have no captions

## Reporting a problem

Use the [accessibility form](https://example.com/access) and we will reply within
five working days.
"""


def licences(edition):
    """A long notice, about 15,000 words, changed throughout between editions."""
    names = ["Apache", "BSD", "MIT", "MPL", "LGPL", "ISC", "Zlib", "Artistic"]
    parts = []
    for n in range(1, 301):
        name = names[n % len(names)]
        verb = "may" if edition == 1 or n % 7 else "must"
        year = 2024 + edition if n % 5 == 0 else 2024
        parts.append(
            f"## Component {n}\n\nThis component is distributed under the {name} "
            f"licence, copyright {year} its contributors. You {verb} copy, modify "
            "and distribute it, provided that the copyright notice and this "
            "permission notice appear in every copy, and that the name of the "
            "copyright holder is not used to promote products derived from it "
            "without prior written permission from the holder.\n"
        )
    return "\n".join(parts)


@contextmanager
def on(year, month, day):
    """Run what is inside as though it were that day.

    Publishing and accepting both stamp the present moment and neither can be
    rewritten afterwards, so a history spread over years has to be made on
    the days it happened.
    """
    moment = datetime(year, month, day, 10, 0, tzinfo=UTC)
    with mock.patch("django.utils.timezone.now", return_value=moment):
        yield


class Command(BaseCommand):
    help = "Seed the demo with the standard accounts and a document in every state."

    def make_site(self):
        """Give the site the address the demo is served at, for the links in its email.

        ``localhost:8021`` unless ``DEMO_SITE_DOMAIN`` names another, such as the
        hostname the demo is reached at over the network.
        """
        Site.objects.update_or_create(
            pk=1,
            defaults={
                "domain": os.environ.get("DEMO_SITE_DOMAIN", "localhost:8021"),
                "name": "django-mvp-compliance demo",
            },
        )

    def handle(self, *args, **options):
        self.make_site()
        for email, (is_staff, is_superuser, codenames) in ACCOUNTS.items():
            self.make_account(email, is_staff, is_superuser, codenames)

        self.make_support_group()

        publisher = get_user_model().objects.get(username="publisher.user")
        self.make_document(
            "Privacy policy",
            drafts=[],
            published=[
                (PRIVACY, (2025, 3, 10)),
                (PRIVACY_NEXT, (2026, 6, 2), PRIVACY_NEXT_SUMMARY),
            ],
            note="two published versions: one in force, one superseded",
            publisher=publisher,
        )
        self.make_document(
            "Terms of use",
            drafts=[],
            published=[(TERMS, (2025, 3, 10))],
            note="one version, in force, published from code with nobody named",
        )
        self.make_departed_publisher_document()
        self.make_document(
            "Impressum",
            drafts=[],
            published=[(IMPRESSUM, (2025, 3, 10))],
            note="a notice, one version in force: read, never agreed to",
            kind=Document.Kind.NOTICE,
        )
        self.make_document(
            "Cookie policy",
            drafts=[COOKIES],
            published=[],
            note="a draft and nothing published — invisible to a visitor",
        )
        self.make_document(
            "Acceptable use",
            drafts=[],
            published=[],
            note="no versions at all",
        )

        self.make_document(
            COMMUNITY,
            drafts=[],
            published=[
                (COMMUNITY_WORDING.format(revision=revision), day, summary)
                for revision, day, summary in [
                    ("first", (2024, 2, 5), ""),
                    ("second", (2024, 11, 18), COMMUNITY_SUMMARIES[0]),
                    ("third", (2025, 7, 1), ""),
                    ("fourth", (2026, 2, 9), COMMUNITY_SUMMARIES[1]),
                    ("fifth", (2026, 9, 14), COMMUNITY_SUMMARIES[2]),
                ]
            ],
            note="five published versions over three years, three with a summary",
        )
        self.make_document(
            MEMBERSHIP,
            drafts=[],
            published=[
                (MEMBERSHIP_WORDING.format(revision=revision), day)
                for revision, day in enumerate(MEMBERSHIP_DAYS, start=1)
            ],
            note="forty published versions since 2013",
        )
        self.make_document(
            "Delivery information",
            drafts=[],
            published=[(DELIVERY, (2025, 3, 10))],
            note="agreed to once, and made a notice afterwards",
        )

        self.make_document(
            "Accessibility statement",
            drafts=[],
            published=[
                (ACCESSIBILITY, (2025, 3, 10)),
                (ACCESSIBILITY_NEXT, (2026, 1, 20)),
                (ACCESSIBILITY_LATEST, (2026, 9, 30)),
            ],
            note="a notice reworded twice, for comparing versions",
            kind=Document.Kind.NOTICE,
        )
        self.make_document(
            "Open source licences",
            drafts=[],
            published=[(licences(1), (2025, 3, 10)), (licences(2), (2026, 5, 4))],
            note="a long notice, two versions changed throughout",
            kind=Document.Kind.NOTICE,
        )

        self.make_translations()
        self.make_acceptances()
        self.make_german_acceptances()
        self.make_asked()
        self.make_uploads()
        self.make_leaving()
        # After the acceptances: one of a notice is refused, so it has to be
        # recorded while the document is still one people agree to.
        Document.objects.filter(name="Delivery information").update(
            kind=Document.Kind.NOTICE
        )
        # People can agree to House rules without being held up by it. Updated
        # rather than created so a demo seeded before the field existed gets it.
        Document.objects.filter(name="House rules").update(enforced=False)

        self.stdout.write(self.style.SUCCESS("Demo data is ready."))

    def make_translations(self):
        """Translations in every state, and a version locked for translation.

        The privacy policy in force has a German translation corrected once and
        no French one. The terms of use have a next version locked for
        translation, with German put live and French still a draft. The
        impressum has a German translation and one in Spanish, a language the
        site no longer offers. The cookie policy's draft can be locked.
        """
        if Translation.objects.exists():
            self.stdout.write("  translations: already seeded")
            return
        translator = get_user_model().objects.get(username="translator.user")
        publisher = get_user_model().objects.get(username="publisher.user")

        privacy = Version.objects.current().get(document__name="Privacy policy")
        first = Translation.objects.create(
            version=privacy, language="de", markdown=PRIVACY_DE.format(wort="erheben")
        )
        with on(2026, 6, 20):
            first.publish(publisher=translator)
        correction = Translation.objects.create(
            version=privacy,
            language="de",
            markdown=PRIVACY_DE.format(wort="verarbeiten"),
            summary=PRIVACY_NEXT_SUMMARY_DE,
        )
        with on(2026, 7, 14):
            correction.publish(publisher=translator)

        terms = Document.objects.get(name="Terms of use")
        pending = Version.objects.create(document=terms, markdown=TERMS_NEXT)
        pending.lock_for_translation(by=publisher)
        german = Translation.objects.create(
            version=pending, language="de", markdown=TERMS_NEXT_DE
        )
        german.publish(publisher=translator)
        Translation.objects.create(
            version=pending, language="fr", markdown=TERMS_NEXT_FR
        )

        impressum = Version.objects.current().get(document__name="Impressum")
        Translation.objects.create(
            version=impressum, language="de", markdown=IMPRESSUM_DE
        ).publish(publisher=translator)
        with override_settings(
            LANGUAGES=[("en", "English"), ("de", "German"), ("es", "Spanish")]
        ):
            Translation.objects.create(
                version=impressum, language="es", markdown=IMPRESSUM_ES
            ).publish(publisher=translator)
        self.stdout.write(
            "  translations: German corrected once, a pending version, and one in "
            "a language no longer offered"
        )

    def make_support_group(self):
        """Put the support account in a group that holds ``skip_agreement``."""
        group, _created = Group.objects.get_or_create(name=SUPPORT_GROUP)
        group.permissions.set(
            Permission.objects.filter(
                content_type__app_label="mvp_compliance", codename="skip_agreement"
            )
        )
        # The accounts that work on documents in the admin are let past too, so
        # they reach it without first agreeing to what the site publishes.
        group.user_set.add(
            *get_user_model().objects.filter(
                username__in=[
                    SUPPORT_ACCOUNT,
                    "editor.user",
                    "publisher.user",
                    "translator.user",
                ]
            )
        )

    def make_departed_publisher_document(self):
        """A version whose publisher's account has since been removed."""
        if Document.objects.filter(name="House rules").exists():
            self.stdout.write("  House rules: already seeded")
            return
        departed = self.make_account(DEPARTED_PUBLISHER, True, False, [])
        self.make_document(
            "House rules",
            drafts=[],
            published=[(HOUSE_RULES, (2025, 9, 1))],
            note="published by an account since removed",
            publisher=departed,
        )
        departed.delete()

    def make_acceptances(self):
        """Record the acceptances the disclosure page is there to produce.

        Each account in ``ACCEPTORS`` is made on every run, as the others are, so
        one that was deleted comes back. Its history is recorded only when it
        holds none: an acceptance cannot be edited or deleted once written, so
        recording one again would add to a history rather than restore it, while a
        recreated account has a new key and so starts with none. The departed
        account cannot come back and is made once, on a database with no
        acceptances.
        """
        fresh = not Acceptance.objects.exists()
        for email, accepted in ACCEPTORS.items():
            person = self.make_account(email, False, False, [])
            if Acceptance.objects.for_person(person).exists():
                self.stdout.write(f"  {email}: acceptances already seeded")
                continue
            for name, number, day in accepted:
                version = Version.objects.get(document__name=name, number=number)
                with on(*day):
                    Acceptance.objects.record(person, version, request=self.request())
            self.stdout.write(f"  {email}: {len(accepted)} acceptances")

        if not fresh:
            return
        departed = self.make_account(DEPARTED, False, False, [])
        privacy = Document.objects.get(name="Privacy policy")
        subject = Acceptance.subject_of(departed)
        for version in privacy.versions.published():
            Acceptance.objects.record(departed, version)
        departed.delete()
        self.stdout.write(
            f"  {DEPARTED}: account removed, records kept — ask for subject {subject}"
        )

    def make_german_acceptances(self):
        """Record the acceptances given on a page shown in German.

        Each keeps the language and the words of the notice the agreement page
        draws in German. Recorded on every run, which is safe: accepting the
        same version twice leaves one record.
        """
        notice = TranslationNotice.for_agreement(ReaderLanguage("de")).text
        for email, accepted in ACCEPTED_IN_GERMAN.items():
            person = get_user_model().objects.get(email=email)
            for name, number, day in accepted:
                version = Version.objects.get(document__name=name, number=number)
                with on(*day):
                    Acceptance.objects.record(
                        person, version, shown=TranslationShown(notice, "de")
                    )
            self.stdout.write(f"  {email}: {len(accepted)} given in German")

    def make_asked(self):
        """Leave each account in ``ASKED`` with the documents it is asked about."""
        for email, accepted in ASKED.items():
            # An account already made with its own permissions keeps them.
            person = get_user_model().objects.filter(email=email).first()
            if email not in ACCOUNTS or person is None:
                person = self.make_account(email, False, False, [])
            for name, number in accepted:
                version = Version.objects.get(document__name=name, number=number)
                with on(2026, 9, 20):
                    Acceptance.objects.record(person, version)
            self.stdout.write(f"  {email}: {len(accepted)} acceptances")

    def make_uploads(self):
        """Give two accounts uploads with real files, for the copy of their data.

        Guarded on each account holding none, since a stored file cannot be told
        from a copy of itself on a second run. An account that was deleted and made
        again holds none, so it gets its uploads back with it.
        """
        for username, uploads in UPLOADS.items():
            owner = get_user_model().objects.get(username=username)
            if Upload.objects.filter(owner=owner).exists():
                self.stdout.write(f"  {username}: uploads already seeded")
                continue
            for title, licence, day, stored in uploads:
                with on(*day):
                    upload = Upload(owner=owner, title=title, licence=licence)
                    upload.uploaded = datetime(*day, 9, 0, tzinfo=UTC)
                    if stored:
                        name, text = stored
                        upload.file.save(name, ContentFile(text.encode()), save=False)
                    upload.save()
            self.stdout.write(f"  {username}: {len(uploads)} uploads")

    def make_leaving(self):
        """Create the accounts the page for deleting an account is tried with, afresh.

        ``leaving.user`` is deleted for real. ``leaving.nameless`` has no email
        address, so it is asked for its username and signs in with it.
        ``undeleted.user`` is one the demo refuses to delete, so the failure can
        be looked at. An account left over from an earlier run is deleted the
        way the page deletes one, so its file goes too, and its acceptances
        outlive it, as any acceptance does.
        """
        model = get_user_model()
        for email in (LEAVING, LEAVING_NAMELESS, UNDELETED):
            username = email.split("@")[0]
            leftover = model.objects.filter(username=username).first()
            if leftover and email != UNDELETED:
                delete_account(leftover, [Uploads()])
            person = self.make_account(email, False, False, [])
            if email == LEAVING_NAMELESS:
                person.email = ""
                person.save()
            Upload.objects.filter(owner=person).delete()
            upload = Upload(owner=person, title="Leaving note", licence="private")
            upload.file.save("note.txt", ContentFile(b"Delete me.\n"), save=False)
            upload.save()
            # Everything in force is accepted, so the site-wide check never
            # stops the account on its way to the page that deletes it.
            for document in Document.objects.outstanding_for(person):
                Acceptance.objects.record(person, document.current)
            self.stdout.write(f"  {username}: an upload and every document accepted")

    def request(self):
        """A request carrying an address, so the optional evidence is reachable.

        The demo turns ``MVP_COMPLIANCE_RECORD_IP_ADDRESS`` on, so a record
        made from a request holds the address it came from and the page has
        that state to show. The package's own default is off.
        """
        request = HttpRequest()
        request.META["REMOTE_ADDR"] = "198.51.100.24"
        return request

    def make_account(self, email, is_staff, is_superuser, codenames):
        """Create or update one account, and set its permissions."""
        model = get_user_model()
        username = email.split("@")[0]
        user, created = model.objects.get_or_create(
            username=username, defaults={"email": email}
        )
        user.email = email
        user.is_staff = is_staff
        user.is_superuser = is_superuser
        user.set_password(PASSWORD)
        user.save()
        user.user_permissions.set(
            Permission.objects.filter(
                content_type__app_label="mvp_compliance", codename__in=codenames
            )
        )
        self.stdout.write(f"  {'created' if created else 'updated'} {email}")
        return user

    def make_document(
        self,
        name,
        drafts,
        published,
        note,
        publisher=None,
        kind=Document.Kind.AGREED,
    ):
        """Create a document and its versions, once.

        A document that already has versions is left alone. Publishing is
        one-way, so re-seeding one cannot be made idempotent by rewriting it.
        """
        document, created = Document.objects.get_or_create(
            name=name, defaults={"slug": SLUGS[name], "kind": kind}
        )
        if not created and document.versions.exists():
            self.stdout.write(f"  {name}: already seeded")
            return
        if document.kind != kind:
            document.kind = kind
            document.save(update_fields=["kind"])

        for markdown, day, *summary in published:
            version = Version.objects.create(
                document=document,
                markdown=markdown,
                summary=summary[0] if summary else "",
            )
            with on(*day):
                version.publish(publisher=publisher)
        for markdown in drafts:
            Version.objects.create(document=document, markdown=markdown)

        self.stdout.write(f"  {name}: {note}")
