"""The check that stops a signed-in person who has not agreed to what is enforced."""

import logging
from collections.abc import Callable
from datetime import datetime
from urllib.parse import urlencode, urlsplit

from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser
from django.contrib.sessions.backends.base import SessionBase
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from django.http.response import HttpResponseBase
from django.urls import NoReverseMatch, Resolver404, get_script_prefix, resolve, reverse
from django.utils import timezone
from django.utils.cache import add_never_cache_headers, patch_vary_headers

from mvp_compliance.conf import (
    agreement_check_interval,
    agreement_exempt_urls,
    agreement_exempt_users,
)
from mvp_compliance.models import Document

logger = logging.getLogger(__name__)

#: Where a clear finding is kept in the session: the primary key of the person
#: it was made for and the time, as a POSIX timestamp.
CLEAR_SINCE_KEY = "mvp_compliance_clear_since"

#: The names of the pages a person confirms who they are on, which a person who
#: is stopped needs to reach their data or delete their account.
CONFIRMATION_VIEW_NAMES = ("account_reauthenticate", "mfa_reauthenticate")


def is_beneath(path: str, root: str) -> bool:
    """Say whether ``path`` is ``root`` or lies below it, a segment at a time.

    Args:
        path: The address being asked for.
        root: An address, with or without a trailing slash.

    Returns:
        Whether ``path`` is ``root`` or begins with ``root`` and a slash.
    """
    root = root.rstrip("/")
    return path == root or path.startswith(f"{root}/")


class AgreementMiddleware:
    """Send a signed-in person to the page that asks, from any address on the site.

    A person is stopped when a document that is enforced is outstanding for
    them, whatever address they asked for. The pages that stay reachable are
    the ones ``is_reachable()`` lists. A visitor who is not signed in is never
    touched. Nothing is checked until the project lists this class in
    ``MIDDLEWARE``, after ``AuthenticationMiddleware``.

    Args:
        get_response: The next middleware or the view.

    Attributes:
        reported_missing_page: Whether the missing page that asks has been
            logged in this process.
    """

    reported_missing_page = False

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponseBase]):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponseBase:
        """Let the request through, or answer it with the page that asks.

        Args:
            request: The request being handled.

        Returns:
            The response of the rest of the stack, or an answer that takes the
            person to the page that asks: for an htmx request a ``200`` with an
            ``HX-Redirect`` header, for a request a script made a ``403``
            naming the page, otherwise a redirect. A ``GET`` or ``HEAD``,
            and a boosted link, carry the address asked for as ``next``; a
            request that visiting an address would not repeat carries none.
            Only a finding that nothing stops the person is written to the
            session, with the person it was made for. It is read back only for
            that person, and only when it is less than
            ``MVP_COMPLIANCE_AGREEMENT_CHECK_INTERVAL`` seconds old, ``60``
            when the project sets none. Writing it does not move the session's
            expiry. With ``0`` nothing is written. The answers that take a
            person to the page that asks are never cached. An account named in
            ``MVP_COMPLIANCE_AGREEMENT_EXEMPT_USERS``, and one that holds the
            ``mvp_compliance.skip_agreement`` permission, are let through
            and nothing is written for them: the permission is asked of a
            person only once they are known to be outstanding.
        """
        user = getattr(request, "user", None)
        if user is None or not user.is_authenticated:
            return self.get_response(request)
        interval = agreement_check_interval()
        if self.is_found_clear(request, user, interval):
            return self.get_response(request)
        if user.get_username() in agreement_exempt_users():
            return self.get_response(request)
        if not Document.objects.enforced_outstanding_for(user).exists():
            if interval > 0:
                self.write_finding(request.session, user)
            return self.get_response(request)
        if user.has_perm("mvp_compliance.skip_agreement"):
            return self.get_response(request)
        try:
            address = reverse("mvp_compliance:agree")
        except NoReverseMatch:
            self.report_missing_page()
            return self.get_response(request)
        if self.is_reachable(request):
            return self.get_response(request)
        return self.send_to_the_page_that_asks(request, address)

    @staticmethod
    def is_found_clear(
        request: HttpRequest, user: AbstractBaseUser, interval: float
    ) -> bool:
        """Say whether the session holds a recent finding that ``user`` is clear.

        Args:
            request: The request being handled.
            user: The signed-in person.
            interval: Seconds a finding stays good.

        Returns:
            Whether the session holds a finding made for this person that is
            less than ``interval`` seconds old. Anything else in its place,
            including a bare timestamp from an earlier release, reads as no
            finding.
        """
        found = request.session.get(CLEAR_SINCE_KEY)
        if not (isinstance(found, list) and len(found) == 2):
            return False
        person, since = found
        return (
            person == str(user.pk)
            and isinstance(since, int | float)
            and 0 <= timezone.now().timestamp() - since < interval
        )

    @staticmethod
    def write_finding(session: SessionBase, user: AbstractBaseUser) -> None:
        """Keep a finding that nothing stops ``user`` in the session.

        Writing marks the session modified, and saving a modified session moves
        its expiry back by the whole lifetime. So the expiry in force is fixed
        as a date first, unless the session already ends with the browser or on
        a date, and the write does not extend it. With a database session the
        date is the stored one; with any other backend, which cannot be asked,
        it is a lifetime from now.

        Args:
            session: The request's session.
            user: The signed-in person the finding is for.
        """
        expiry = session.get("_session_expiry")
        if not (
            session.get_expire_at_browser_close() or isinstance(expiry, str | datetime)
        ):
            session.set_expiry(AgreementMiddleware.stored_expiry(session))
        session[CLEAR_SINCE_KEY] = [str(user.pk), timezone.now().timestamp()]

    @staticmethod
    def stored_expiry(session: SessionBase) -> datetime:
        """Return the date the session ends, as it was last saved.

        Args:
            session: The request's session.

        Returns:
            The stored ``expire_date`` for a database-backed session, otherwise
            a lifetime from now.
        """
        model = getattr(session, "model", None)
        if model is not None and session.session_key:
            stored = (
                model.objects.filter(session_key=session.session_key)
                .values_list("expire_date", flat=True)
                .first()
            )
            if stored is not None:
                return stored  # type: ignore[no-any-return]
        return session.get_expiry_date()

    @staticmethod
    def report_missing_page() -> None:
        """Log, once in this process, that the page that asks has no address.

        The system check reports it at start-up, but checks can be silenced and
        a server that does not start through ``manage.py`` never runs them.
        """
        if not AgreementMiddleware.reported_missing_page:
            AgreementMiddleware.reported_missing_page = True
            logger.warning(
                "The page that asks a person to agree has no address, so nobody "
                "is stopped. Add path('legal/', include('mvp_compliance.urls')) "
                "to the project's URLconf."
            )

    @staticmethod
    def send_to_the_page_that_asks(request: HttpRequest, address: str) -> HttpResponse:
        """Answer a stopped request with the page that asks.

        Both answers depend on whether the person has agreed, so neither may be
        stored by a cache.

        Args:
            request: The request being handled.
            address: The address of the page that asks.

        Returns:
            For an htmx request a ``200`` with an ``HX-Redirect`` header. For a
            request a script made, which the browser marks with a
            ``Sec-Fetch-Mode`` other than ``navigate``, a ``403`` with an
            ``Agreement-Page`` header naming the page: a script follows a
            redirect to a ``200`` page and would take the answer for success.
            Otherwise a redirect.
        """
        returning = f"{address}?{urlencode({'next': request.get_full_path()})}"
        mode = request.headers.get("Sec-Fetch-Mode")
        if request.headers.get("HX-Request") == "true":
            boosted = request.method == "GET" and (
                request.headers.get("HX-Boosted") == "true"
            )
            response = HttpResponse()
            response["HX-Redirect"] = returning if boosted else address
            patch_vary_headers(response, ["HX-Request"])
        elif mode is not None and mode != "navigate":
            response = HttpResponse(status=403)
            response["Agreement-Page"] = address
        elif request.method in ("GET", "HEAD"):
            response = HttpResponseRedirect(returning)
        else:
            response = HttpResponseRedirect(address)
        if mode is not None:
            patch_vary_headers(response, ["Sec-Fetch-Mode"])
        add_never_cache_headers(response)
        return response

    def is_reachable(self, request: HttpRequest) -> bool:
        """Say whether the address asked for is kept reachable.

        Args:
            request: The request being handled.

        Returns:
            Whether the address is the page that asks, one of this package's own
            pages, a sign-out address (``account_logout``, ``logout`` or
            ``admin:logout``), a page that confirms who the person is
            (``account_reauthenticate``, ``mfa_reauthenticate``), a path beneath
            ``STATIC_URL`` or ``MEDIA_URL``, or
            a path beneath an entry of
            ``MVP_COMPLIANCE_AGREEMENT_EXEMPT_URLS``. ``STATIC_URL`` and
            ``MEDIA_URL`` cover nothing when they are unset, are the site root,
            or name another host. An entry is compared with ``request.path_info``,
            ``"/"`` covers every address and an empty entry covers nothing.
            "Beneath" is read a path segment at a time.
        """
        if request.path == reverse("mvp_compliance:agree"):
            return True
        try:
            match = resolve(request.path_info)
        except Resolver404:
            pass
        else:
            if "mvp_compliance" in match.app_names or match.view_name in (
                "account_logout",
                "logout",
                "admin:logout",
                *CONFIRMATION_VIEW_NAMES,
            ):
                return True
        for url in (settings.STATIC_URL, settings.MEDIA_URL):
            # The site root, whichever prefix was in force when Django read it.
            if not url or url.rstrip("/") in ("", get_script_prefix().rstrip("/")):
                continue
            parts = urlsplit(url)
            if parts.scheme or parts.netloc:
                continue
            if is_beneath(request.path, url):
                return True
        for entry in agreement_exempt_urls():
            if entry and is_beneath(request.path_info, entry):
                return True
        return False
