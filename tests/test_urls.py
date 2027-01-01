"""Tests for mvp_compliance.urls: which addresses exist under which conditions."""

import pytest
from django.urls import NoReverseMatch, resolve, reverse

from mvp_compliance.models import Document

#: The package's page behind each reserved slug.
PAGE_FOR_SLUG = {
    "agree": "agree",
    "agreed": "agreed",
    "data": "personal-data",
    "delete": "delete-account",
    "deleted": "account-deleted",
}


def exists(name: str) -> bool:
    try:
        reverse(f"mvp_compliance:{name}")
    except NoReverseMatch:
        return False
    return True


class TestWhichPagesAreMounted:
    def test_a_project_that_declares_nothing_has_neither_the_data_nor_the_delete_page(
        self,
    ):
        assert [exists(n) for n in ("personal-data", "delete-account")] == [False] * 2

    def test_the_page_that_asks_and_the_list_are_always_mounted(self):
        assert exists("agree") and exists("agreed")

    def test_declaring_what_is_held_mounts_the_data_page_and_not_deletion(
        self, declare
    ):
        declare("tests.kinds.Notes")

        assert exists("personal-data")
        assert not exists("delete-account")
        assert not exists("account-deleted")

    def test_an_empty_declaration_still_mounts_the_data_page(self, declare):
        declare()

        assert exists("personal-data")

    def test_saying_how_each_kind_is_deleted_mounts_the_delete_pages(self, declare):
        declare("tests.kinds.DeletesNotes")

        assert exists("delete-account") and exists("account-deleted")

    def test_one_silent_kind_leaves_deletion_unmounted(self, declare):
        declare("tests.kinds.DeletesNotes", "tests.kinds.Custom")

        assert not exists("delete-account")


class TestReservedSlugsKeepTheirAddress:
    def test_every_reserved_slug_has_a_page_listed_here(self):
        assert set(PAGE_FOR_SLUG) == set(Document.RESERVED_SLUGS)

    @pytest.mark.django_db
    @pytest.mark.parametrize("slug", sorted(PAGE_FOR_SLUG))
    def test_the_address_answers_with_the_packages_page_not_a_document(
        self, declare, slug
    ):
        # With every page mounted, a document created from code under the slug
        # still cannot take its address: the route order alone keeps it.
        declare("tests.kinds.DeletesNotes")
        Document.objects.create(name=slug.title(), slug=slug)

        match = resolve(f"/legal/{slug}/")

        assert match.url_name == PAGE_FOR_SLUG[slug]
