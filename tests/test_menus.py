"""Tests for mvp_compliance.menus."""

import logging

import pytest
from django.urls import reverse
from mvp.menus import AccountCenterMenu


def agreed_entries(request):
    """The processed account-area entries that lead to the list of agreed documents."""
    return [
        child
        for child in AccountCenterMenu.process(request).descendants
        if child.name == "agreed-documents"
    ]


@pytest.mark.django_db
class TestAccountAreaEntry:
    """US-1 scenario 10, SC-004: the list is reached from the account area's own menu."""

    def test_a_signed_in_request_finds_an_entry_to_the_list_in_the_account_menu(
        self, rf, user
    ):
        request = rf.get(reverse("account-center"))
        request.user = user

        entries = agreed_entries(request)

        assert [entry.url for entry in entries] == [reverse("mvp_compliance:agreed")]

    def test_on_the_list_the_entry_is_selected_and_the_page_is_drawn_with_the_account_menu(
        self, client, user
    ):
        client.force_login(user)

        response = client.get(reverse("mvp_compliance:agreed"))

        entries = agreed_entries(response.wsgi_request)
        assert [entry.selected for entry in entries] == [True]
        assert response.context["mounted_menu"].name == AccountCenterMenu.name


@pytest.mark.django_db
@pytest.mark.urls("tests.urls_mvp_only")
class TestWithoutThePackagePages:
    """US-3 scenario 3: a project that mounts only django-mvp's pages gets no entry
    for the list and no failure."""

    def test_the_account_menu_has_no_entry_for_the_list(self, rf, user):
        request = rf.get("/account/")
        request.user = user

        assert agreed_entries(request) == []

    def test_the_account_areas_landing_page_answers(self, client, user):
        client.force_login(user)

        response = client.get(reverse("account-center"))

        assert response.status_code == 200


@pytest.mark.django_db
class TestPrivacyHeading:
    """The package's entries sit under one heading of their own in the account area."""

    def test_the_three_entries_are_under_the_privacy_heading(self):
        group = AccountCenterMenu.get("privacy", maxlevel=1)

        assert group.extra_context["label"] == "Privacy"
        assert [entry.name for entry in group.children] == [
            "agreed-documents",
            "personal-data",
            "delete-account",
        ]

    def test_no_entry_of_the_package_sits_outside_the_heading(self, rf, user):
        request = rf.get(reverse("account-center"))
        request.user = user

        names = [child.name for child in AccountCenterMenu.process(request).children]

        assert not {"agreed-documents", "personal-data", "delete-account"} & set(names)


@pytest.mark.django_db
class TestEntriesFollowWhatIsMounted:
    """An entry whose page is mounted only under a condition is offered under the
    same condition, so the menu never tries to reach a page that is not there."""

    @pytest.mark.parametrize(
        ("kinds", "expected"),
        [
            (None, ["agreed-documents"]),
            (["tests.kinds.Notes"], ["agreed-documents", "personal-data"]),
            (
                ["tests.kinds.DeletesNotes"],
                ["agreed-documents", "personal-data", "delete-account"],
            ),
        ],
        ids=["nothing-declared", "deletion-not-declared", "deletion-declared"],
    )
    def test_only_mounted_pages_have_entries_and_nothing_is_logged(
        self, rf, user, settings, declare, caplog, kinds, expected
    ):
        settings.FLEX_MENUS = {**settings.FLEX_MENUS, "log_url_failures": True}
        if kinds is not None:
            declare(*kinds)
        request = rf.get(reverse("account-center"))
        request.user = user

        with caplog.at_level(logging.WARNING, logger="flex_menu"):
            menu = AccountCenterMenu.process(request)

        privacy = next(child for child in menu.children if child.name == "privacy")
        assert [entry.name for entry in privacy.visible_children] == expected
        assert [r for r in caplog.records if r.name.startswith("flex_menu")] == []


@pytest.mark.django_db
@pytest.mark.urls("tests.urls_mvp_only")
class TestPrivacyHeadingWithoutThePackagePages:
    """Without the package's pages the heading has nothing under it and is not drawn."""

    def test_the_heading_is_left_out(self, rf, user):
        request = rf.get("/account/")
        request.user = user

        menu = AccountCenterMenu.process(request)

        assert [
            c.name for c in menu.children if c.name == "privacy" and c.visible
        ] == []
