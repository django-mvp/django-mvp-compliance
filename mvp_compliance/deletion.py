"""Deleting a person's account and what the project holds about them."""

import logging

from django.contrib.auth.models import AbstractBaseUser
from django.db import transaction

from mvp_compliance.exceptions import AccountDeletionError
from mvp_compliance.personal_data import PersonalData, kind_path

logger = logging.getLogger(__name__)


def delete_account(user: AbstractBaseUser, kinds: list[PersonalData]) -> bool:
    """Erase every kind's records about ``user``, then delete the account.

    All of it happens in one transaction: if any step fails, including the
    commit, nothing is deleted. Acceptances are left to
    ``keep_or_remove_acceptances``, as for any removal of an account.

    The account's row is locked first, so two submissions that arrive together
    delete once: the second finds the account gone and erases and announces
    nothing.

    Args:
        user: The account to delete.
        kinds: The kinds to erase, in the order to erase them.

    Returns:
        ``True`` when this call deleted the account, ``False`` when it was
        already gone.

    Raises:
        AccountDeletionError: When a kind's ``erase``, the deletion of the
            account or the commit fails, leaving the account in place. A step a
            kind registered with ``transaction.on_commit`` that fails after the
            commit is logged, not raised, because the deletion is done. It names the kind, or ``"account"``,
            and carries the original error as its cause.
    """
    current = "account"
    pk = user.pk
    base = user._meta.model._base_manager
    try:
        with transaction.atomic():
            # The base manager, as Django's own deletion reads rows: a default
            # manager that filters (by tenant, or a soft-delete flag) would
            # say a row is gone that is not.
            if not base.select_for_update().filter(pk=pk).exists():
                return False
            for kind in kinds:
                current = kind_path(kind)
                kind.erase(user)
            current = "account"
            user.delete()
    except Exception as error:
        # A step a kind left to run after the commit can fail once the
        # deletion is done. The account's absence is what says it was.
        if base.filter(pk=pk).exists():
            raise AccountDeletionError(current) from error
        logger.exception("A step after the deletion of user %s failed", pk)
    return True
