"""Tests for mvp_compliance.checks."""

from unittest.mock import patch

import pytest
from django.apps import apps
from django.conf import settings
from django.contrib.auth.middleware import AuthenticationMiddleware
from django.core.checks import run_checks
from django.test import override_settings
from django.urls import NoReverseMatch

AGREEMENT = "mvp_compliance.middleware.AgreementMiddleware"
AUTHENTICATION = "django.contrib.auth.middleware.AuthenticationMiddleware"
SESSIONS = "django.contrib.sessions.middleware.SessionMiddleware"
OURS = {"mvp_compliance.E001", "mvp_compliance.E002"}


class SiteAuthenticationMiddleware(AuthenticationMiddleware):
    """A project's own subclass, which identifies the signed-in user all the same."""


def reported(*middleware):
    """The ids of this package's checks that fire with ``middleware`` listed."""
    with override_settings(MIDDLEWARE=list(middleware)):
        return {message.id for message in run_checks(databases=[])} & OURS


class TestAgreementChecks:
    def test_a_project_that_configured_the_check_correctly_is_told_nothing(self):
        assert reported(SESSIONS, AUTHENTICATION, AGREEMENT) == set()

    @pytest.mark.urls("tests.urls_mvp_only")
    def test_pages_of_the_package_that_are_not_mounted_are_an_error(self):
        assert reported(SESSIONS, AUTHENTICATION, AGREEMENT) == {"mvp_compliance.E001"}

    def test_the_check_listed_ahead_of_authentication_is_an_error(self):
        assert reported(SESSIONS, AGREEMENT, AUTHENTICATION) == {"mvp_compliance.E002"}

    def test_the_check_with_no_authentication_middleware_at_all_is_an_error(self):
        assert reported(SESSIONS, AGREEMENT) == {"mvp_compliance.E002"}

    def test_a_subclass_of_the_authentication_middleware_ahead_of_it_is_enough(self):
        subclass = f"{__name__}.SiteAuthenticationMiddleware"

        assert reported(SESSIONS, subclass, AGREEMENT) == set()

    @pytest.mark.urls("tests.urls_mvp_only")
    def test_nothing_is_reported_while_the_middleware_is_not_listed(self):
        assert reported(SESSIONS) == set()


class TestListSettingChecks:
    @pytest.mark.parametrize(
        "setting",
        [
            "MVP_COMPLIANCE_AGREEMENT_EXEMPT_URLS",
            "MVP_COMPLIANCE_AGREEMENT_EXEMPT_USERS",
        ],
    )
    def test_a_list_setting_given_as_a_string_is_an_error(self, setting):
        with override_settings(
            MIDDLEWARE=[SESSIONS, AUTHENTICATION, AGREEMENT], **{setting: "/help/"}
        ):
            ids = {message.id for message in run_checks(databases=[])}

        assert "mvp_compliance.E003" in ids

    @pytest.mark.parametrize(
        "setting",
        [
            "MVP_COMPLIANCE_AGREEMENT_EXEMPT_URLS",
            "MVP_COMPLIANCE_AGREEMENT_EXEMPT_USERS",
        ],
    )
    def test_a_list_setting_given_as_a_list_is_told_nothing(self, setting):
        with override_settings(
            MIDDLEWARE=[SESSIONS, AUTHENTICATION, AGREEMENT], **{setting: ["/help/"]}
        ):
            ids = {message.id for message in run_checks(databases=[])}

        assert "mvp_compliance.E003" not in ids

    @pytest.mark.parametrize("interval", [float("inf"), float("nan"), -1])
    def test_an_interval_that_is_not_finite_or_is_negative_is_an_error(self, interval):
        with override_settings(
            MIDDLEWARE=[SESSIONS, AUTHENTICATION, AGREEMENT],
            MVP_COMPLIANCE_AGREEMENT_CHECK_INTERVAL=interval,
        ):
            ids = {message.id for message in run_checks(databases=[])}

        assert "mvp_compliance.E004" in ids

    @pytest.mark.parametrize("value", [None, {"a"}, 5])
    @pytest.mark.parametrize(
        "setting",
        [
            "MVP_COMPLIANCE_AGREEMENT_EXEMPT_URLS",
            "MVP_COMPLIANCE_AGREEMENT_EXEMPT_USERS",
        ],
    )
    def test_a_list_setting_that_is_not_a_list_or_tuple_is_an_error(
        self, setting, value
    ):
        with override_settings(
            MIDDLEWARE=[SESSIONS, AUTHENTICATION, AGREEMENT], **{setting: value}
        ):
            ids = {message.id for message in run_checks(databases=[])}

        assert "mvp_compliance.E003" in ids

    @pytest.mark.parametrize(
        ("urls", "expected"),
        [(["/"], "W001"), (["help/"], "W002"), (["/help/", ""], None)],
    )
    def test_an_exempt_address_that_covers_everything_or_nothing_is_a_warning(
        self, urls, expected
    ):
        with override_settings(
            MIDDLEWARE=[SESSIONS, AUTHENTICATION, AGREEMENT],
            MVP_COMPLIANCE_AGREEMENT_EXEMPT_URLS=urls,
        ):
            ids = {message.id for message in run_checks(databases=[])}

        warned = {id for id in ids if id.startswith("mvp_compliance.W")}
        assert warned == ({f"mvp_compliance.{expected}"} if expected else set())

    @pytest.mark.parametrize("interval", ["60", None, True])
    def test_an_interval_that_is_not_a_number_is_an_error(self, interval):
        with override_settings(
            MIDDLEWARE=[SESSIONS, AUTHENTICATION, AGREEMENT],
            MVP_COMPLIANCE_AGREEMENT_CHECK_INTERVAL=interval,
        ):
            ids = {message.id for message in run_checks(databases=[])}

        assert "mvp_compliance.E004" in ids

    @pytest.mark.parametrize("interval", [0, 5, 2.5])
    def test_an_interval_that_is_a_number_is_not_reported(self, interval):
        with override_settings(
            MIDDLEWARE=[SESSIONS, AUTHENTICATION, AGREEMENT],
            MVP_COMPLIANCE_AGREEMENT_CHECK_INTERVAL=interval,
        ):
            ids = {message.id for message in run_checks(databases=[])}

        assert "mvp_compliance.E004" not in ids


class TestSettingChecks:
    @pytest.mark.parametrize("value", [["privacy"], {"privacy"}, "privacy", 3])
    def test_documents_that_are_not_a_mapping_are_an_error_with_the_middleware_off(
        self, value
    ):
        with override_settings(MVP_COMPLIANCE_DOCUMENTS=value):
            ids = {message.id for message in run_checks(databases=[])}

        assert "mvp_compliance.E010" in ids

    def test_documents_that_are_a_mapping_are_told_nothing(self):
        with override_settings(MVP_COMPLIANCE_DOCUMENTS={"privacy": "Privacy"}):
            ids = {message.id for message in run_checks(databases=[])}

        assert "mvp_compliance.E010" not in ids

    @pytest.mark.parametrize(
        ("value", "reported"),
        [
            ("no-such-name", True),
            ("mvp_compliance:agree", False),
            ("/dashboard/", False),
            ("https://example.com/", False),
        ],
    )
    def test_a_redirect_name_that_does_not_reverse_is_an_error(self, value, reported):
        with override_settings(MVP_COMPLIANCE_AGREEMENT_REDIRECT_URL=value):
            ids = {message.id for message in run_checks(databases=[])}

        assert ("mvp_compliance.E011" in ids) is reported


PERSONAL_DATA = {
    "mvp_compliance.E005",
    "mvp_compliance.E006",
    "mvp_compliance.E007",
    "mvp_compliance.E008",
    "mvp_compliance.E009",
    "mvp_compliance.E012",
    "mvp_compliance.E013",
    "mvp_compliance.E014",
    "mvp_compliance.W003",
}
NOTES = "tests.kinds.Notes"
ACCOUNT_MIDDLEWARE = "allauth.account.middleware.AccountMiddleware"


def personal_data_messages(**overrides):
    """This check's messages, with the given settings overridden."""
    with override_settings(**overrides):
        return [
            message
            for message in run_checks(databases=[])
            if message.id in PERSONAL_DATA
        ]


def declared(*paths, **overrides):
    """This check's messages when the project declares ``paths``."""
    return personal_data_messages(MVP_COMPLIANCE_PERSONAL_DATA=list(paths), **overrides)


class TestPersonalDataCheck:
    def test_a_project_that_declares_nothing_is_told_nothing(self):
        assert personal_data_messages() == []

    def test_an_empty_declaration_is_told_nothing(self):
        assert declared() == []

    def test_a_valid_declaration_is_told_nothing(self):
        assert declared(NOTES, "tests.kinds.Custom") == []

    def test_a_tuple_is_as_good_as_a_list(self):
        messages = personal_data_messages(MVP_COMPLIANCE_PERSONAL_DATA=(NOTES,))

        assert messages == []

    def test_a_string_instead_of_a_list_is_one_error(self):
        messages = personal_data_messages(MVP_COMPLIANCE_PERSONAL_DATA=NOTES)

        assert [message.id for message in messages] == ["mvp_compliance.E005"]

    def test_a_path_that_cannot_be_imported_is_an_error_naming_it(self):
        messages = declared("tests.kinds.Nothing")

        assert [message.id for message in messages] == ["mvp_compliance.E006"]
        assert "tests.kinds.Nothing" in messages[0].msg

    def test_a_bad_path_is_reported_with_the_routes_loaded(self, declare):
        declare("tests.kinds.Nothing")

        ids = [
            message.id
            for message in run_checks(databases=[])
            if message.id in PERSONAL_DATA
        ]

        assert ids == ["mvp_compliance.E006"]

    def test_a_kind_with_the_agreements_key_is_an_error_naming_it(self):
        messages = declared("tests.kinds.Agreements")

        assert [message.id for message in messages] == ["mvp_compliance.E006"]
        assert "tests.kinds.Agreements" in messages[0].msg

    def test_a_class_that_is_not_a_kind_is_an_error_naming_it(self):
        messages = declared("tests.kinds.NotAKind")

        assert [message.id for message in messages] == ["mvp_compliance.E006"]
        assert "tests.kinds.NotAKind" in messages[0].msg

    def test_an_entry_that_is_not_a_string_is_an_error(self):
        messages = declared(42)

        assert [message.id for message in messages] == ["mvp_compliance.E006"]

    def test_each_bad_path_is_its_own_error(self):
        messages = declared("tests.kinds.Nothing", NOTES, "tests.kinds.NotAKind")

        assert [message.id for message in messages] == ["mvp_compliance.E006"] * 2

    def test_a_field_the_model_lacks_is_an_error_naming_the_kind(self):
        messages = declared("tests.kinds.MissingField")

        assert [message.id for message in messages] == ["mvp_compliance.E007"]
        assert "tests.kinds.MissingField" in messages[0].msg

    def test_two_kinds_with_the_same_key_are_an_error_naming_both(self):
        messages = declared(NOTES, "tests.other_kinds.Notes")

        assert [message.id for message in messages] == ["mvp_compliance.E006"]
        assert NOTES in messages[0].msg
        assert "tests.other_kinds.Notes" in messages[0].msg

    def test_allauth_not_installed_is_an_error(self):
        installed = apps.is_installed

        with patch.object(
            apps,
            "is_installed",
            side_effect=lambda name: name != "allauth.account" and installed(name),
        ):
            messages = declared(NOTES)

        assert [message.id for message in messages] == ["mvp_compliance.E008"]

    def test_the_account_middleware_missing_is_an_error(self):
        middleware = [
            name for name in settings.MIDDLEWARE if name != ACCOUNT_MIDDLEWARE
        ]

        messages = declared(NOTES, MIDDLEWARE=middleware)

        assert [message.id for message in messages] == ["mvp_compliance.E008"]

    def test_allauth_is_not_asked_for_while_nothing_is_declared(self):
        middleware = [
            name for name in settings.MIDDLEWARE if name != ACCOUNT_MIDDLEWARE
        ]

        assert personal_data_messages(MIDDLEWARE=middleware) == []


class TestKindChecks:
    @pytest.mark.parametrize(
        ("kind", "expected"),
        [
            ("ListsGroups", "E007"),
            ("ListsReverseRelation", "E007"),
            ("Bare", "E013"),
            ("OddKey", "E014"),
            ("CannotBeCreated", "E006"),
        ],
    )
    def test_a_kind_that_cannot_work_is_an_error_naming_it(self, kind, expected):
        messages = declared(f"tests.kinds.{kind}")

        assert [message.id for message in messages] == [f"mvp_compliance.{expected}"]
        assert f"tests.kinds.{kind}" in messages[0].msg

    def test_a_kind_deleted_with_the_account_that_does_not_cascade_is_a_warning(self):
        messages = declared("tests.kinds.WithAccountNoCascade")

        assert [message.id for message in messages] == ["mvp_compliance.W003"]

    def test_a_kind_deleted_with_the_account_that_cascades_is_told_nothing(self):
        assert declared("tests.kinds.WithAccount") == []

    def test_a_kind_over_the_user_model_deleted_with_the_account_is_told_nothing(self):
        assert declared("tests.kinds.UserProfile") == []

    def test_allauth_addresses_that_are_not_mounted_are_an_error(self):
        with patch("mvp_compliance.checks.reverse", side_effect=NoReverseMatch):
            messages = declared(NOTES)

        assert [message.id for message in messages] == ["mvp_compliance.E012"]


class TestErasureCheck:
    def test_delete_with_no_rows_to_delete_is_an_error_naming_the_kind(self):
        messages = declared("tests.kinds.DeletesWithNoRows")

        assert [message.id for message in messages] == ["mvp_compliance.E009"]
        assert "tests.kinds.DeletesWithNoRows" in messages[0].msg

    def test_one_silent_kind_in_a_mixed_declaration_is_an_error_naming_it(self):
        messages = declared("tests.kinds.DeletesNotes", "tests.kinds.Custom")

        assert [message.id for message in messages] == ["mvp_compliance.E009"]
        assert "tests.kinds.Custom" in messages[0].msg

    def test_each_silent_kind_is_its_own_error(self):
        messages = declared(
            "tests.kinds.Erases", "tests.kinds.Custom", "tests.kinds.StillSilent"
        )

        assert [message.id for message in messages] == ["mvp_compliance.E009"] * 2
        assert "tests.kinds.Custom" in messages[0].msg
        assert "tests.kinds.StillSilent" in messages[1].msg

    def test_an_erasure_that_is_neither_constant_is_an_error_naming_the_kind(self):
        messages = declared("tests.kinds.NeitherConstant")

        assert [message.id for message in messages] == ["mvp_compliance.E009"]
        assert "tests.kinds.NeitherConstant" in messages[0].msg

    def test_a_declaration_where_every_kind_is_silent_is_told_nothing(self):
        assert declared(NOTES, "tests.kinds.Custom") == []

    def test_a_declaration_where_every_kind_says_how_is_told_nothing(self):
        messages = declared(
            "tests.kinds.DeletesNotes", "tests.kinds.WithAccount", "tests.kinds.Erases"
        )

        assert messages == []
