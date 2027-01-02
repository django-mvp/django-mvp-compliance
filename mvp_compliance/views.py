"""The pages a visitor reads, and the page that asks a person to agree."""

import logging
import tempfile
from collections.abc import Callable
from datetime import datetime
from functools import wraps
from typing import IO, Any, cast
from urllib.parse import unquote, urlencode, urljoin, urlsplit

from django.apps import apps
from django.conf import settings
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_not_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import DatabaseError, models, transaction
from django.http import (
    FileResponse,
    Http404,
    HttpRequest,
    HttpResponseRedirect,
)
from django.http.response import HttpResponseBase
from django.shortcuts import resolve_url
from django.urls import NoReverseMatch, reverse
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.utils.formats import date_format
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from mvp.config import MVP_CONFIG
from mvp.views.detail import MVPDetailView
from mvp.views.extra import MVPTemplateView

from mvp_compliance.comparison import Comparison
from mvp_compliance.conf import (
    acceptances_survive_account_removal,
    agreement_redirect_url,
    site_local_time,
)
from mvp_compliance.deletion import delete_account
from mvp_compliance.exceptions import AccountDeletionError, PersonalDataError
from mvp_compliance.forms import DeleteAccountForm
from mvp_compliance.models import (
    Acceptance,
    Document,
    RecordError,
    Translation,
    TranslationShown,
    Version,
)
from mvp_compliance.personal_data import (
    AgreementsPersonalData,
    PersonalData,
    PersonalDataCopy,
    get_personal_data,
)
from mvp_compliance.reading import ReaderLanguage, TranslationNotice
from mvp_compliance.signals import account_deleted, personal_data_copied


def reauthentication_required(
    view: Callable[..., HttpResponseBase],
) -> Callable[..., HttpResponseBase]:
    """Ask django-allauth to confirm who the person is before ``view`` runs.

    allauth's decorator imports its models, which raises when the app is
    installed in the environment and not in ``INSTALLED_APPS``, so it is
    imported when a request arrives. The pages answer 404 first when the app is
    not installed, so the import is never reached in a project without it.

    Args:
        view: The view method to wrap.

    Returns:
        The wrapped method.
    """

    @wraps(view)
    def confirmed(*args, **kwargs):
        from allauth.account.decorators import (
            reauthentication_required as confirm_with_allauth,
        )

        return confirm_with_allauth(view)(*args, **kwargs)

    return confirmed


logger = logging.getLogger(__name__)


class ReadableDocumentView(MVPDetailView):
    """What the document page and the comparison page share.

    Both show one readable document, titled with its name, beside the side
    panel listing every readable document (``c-compliance.documents``).
    """

    model = Document

    def get_queryset(self):
        """Return the documents with a version in force."""
        return Document.objects.readable()

    def get_page_title(self):
        """Return the document's name."""
        return self.object.name

    def get_context_data(self, **kwargs):
        """Add the documents the side panel lists, in name order."""
        context = super().get_context_data(**kwargs)
        context["documents"] = Document.objects.readable().order_by("name")
        return context


@method_decorator(login_not_required, name="dispatch")
class DocumentView(ReadableDocumentView):
    """The document's one canonical page.

    It shows the version in force by default, or any published version with
    ``?version=<number>``. Readable by anyone (FS-004 US-1). A slug that names no
    document, a document with nothing published, or a ``?version=`` value that
    names no published version of it, is "not found" for everybody, signed in or
    not (FS-004 US-1, US-2).
    Nothing here offers a link to edit or delete: the authoring surface is the
    admin. Remains readable under ``LoginRequiredMiddleware``, since a person
    deciding whether to sign up has to be able to read what they would agree to.
    """

    template_name = "mvp_compliance/document_detail.html"
    version: Version | None = None
    translation: Translation | None = None
    translation_read = False

    def get_context_data(self, **kwargs):
        """Add the version shown and the published versions.

        A reader whose language has a live translation of the version shown is
        given it as ``reading``, with the ``notice`` that it is a translation and
        ``original_url`` to the original. ``?original=1`` gives no ``reading``, and
        a ``notice`` with ``translation_url`` back to the translation. Each is
        empty when there is nothing to show.
        """
        context = super().get_context_data(**kwargs)
        context["version"] = self.get_version()
        context["versions"] = self.object.versions.published().order_by("-published_at")
        context.update(self.get_reading())
        return context

    def get_reading(self) -> dict[str, Any]:
        """Work out what the page offers a reader who has a translation.

        Returns:
            The context ``reading``, ``notice``, ``original_url`` and
            ``translation_url``, all empty for a reader with no translation of
            the version shown.
        """
        reading: dict[str, Any] = {
            "reading": None,
            "notice": None,
            "original_url": "",
            "translation_url": "",
        }
        translation = self.get_translation()
        if translation is None:
            return reading
        reader = ReaderLanguage.active()
        if self.request.GET.get("original") == "1":
            reading["notice"] = TranslationNotice.for_original(
                reader, translation.language
            )
            reading["translation_url"] = self.get_address()
        else:
            reading["reading"] = translation
            reading["notice"] = TranslationNotice.for_document(reader)
            reading["original_url"] = self.get_address(original=True)
        return reading

    def get_translation(self) -> Translation | None:
        """Return the live translation that serves this reader, if there is one.

        One query when the site offers a language the reader can be served in,
        and none otherwise. Read once for a request, and read when the original
        is asked for too, so the page can lead back to it.

        Returns:
            The wording of the version shown in the reader's language.
        """
        if not self.translation_read:
            version = self.get_version()
            found = ReaderLanguage.active().lookup([version])
            self.translation = found.get(version.pk)
            self.translation_read = True
        return self.translation

    def get_address(self, original: bool = False) -> str:
        """Return this page's address for the version shown.

        Args:
            original: Whether to ask for the original rather than a translation.

        Returns:
            The document's address, with ``?version=`` when the request gave
            one, and ``original=1`` beside it when the original is asked for.
        """
        query: dict[str, Any] = {}
        if "version" in self.request.GET:
            query["version"] = self.get_version().number
        if original:
            query["original"] = "1"
        address = reverse("mvp_compliance:document", args=[self.object.slug])
        return f"{address}?{urlencode(query)}" if query else address

    def get_version(self) -> Version:
        """Return the version shown: named by ``?version=``, or the one in force.

        One query over ``published().with_replaced_at()``, so the query count
        stays the same whether or not the parameter is given (FS-004 US-2).
        Read once for a request.
        """
        if self.version is not None:
            return self.version
        number = self.request.GET.get("version")
        versions = self.object.versions.published().with_replaced_at()
        version: Version | None
        if number is None:
            version = versions.filter(status=Version.Status.CURRENT).first()
        else:
            version = versions.filter(number=number).first()
        if version is None:
            raise Http404(_("No version found"))
        self.version = version
        return version

    def get_page_lead(self):
        """Say which version this is and, for a signed-in person, when they agreed.

        Returns:
            ``v2026.1 - <date>``, continued with ``· Agreed on <date>`` when the
            signed-in visitor accepted that version, except on a notice, which
            nobody agrees to.
        """
        version = self.get_version()
        line = _("v%(number)s - %(date)s") % {
            "number": version.number,
            "date": date_format(site_local_time(cast(datetime, version.published_at))),
        }
        user = self.request.user
        if not user.is_authenticated or version.document.kind == Document.Kind.NOTICE:
            return line
        agreed_at = (
            Acceptance.objects.for_person(user)
            .filter(version=version)
            .values_list("accepted_at", flat=True)
            .first()
        )
        if agreed_at is None:
            return line
        return _("%(published)s · Agreed on %(date)s") % {
            "published": line,
            "date": date_format(site_local_time(agreed_at)),
        }

    def get_breadcrumbs(self):
        """Return the document's name as the whole trail."""
        # mvp's default builds its own trail and never reads ``breadcrumbs``.
        return [{"text": self.get_page_title()}]


@method_decorator(login_not_required, name="dispatch")
class ComparisonView(ReadableDocumentView):
    """Two published versions of one document, compared word by word (FS-005).

    ``?from=`` and ``?to=`` name the two by number, in either order. Readable
    by anyone, like the document's page, and "not found" for anything that is
    not a published version of this document, for a missing number, and for a
    document with only one published version. Readable under
    ``LoginRequiredMiddleware``, like the document's page.
    """

    template_name = "mvp_compliance/comparison.html"

    def get(self, request: HttpRequest, *args: Any, **kwargs: Any):
        """Read the document's published versions once and compare the two named.

        Args:
            request: The current request.
            *args: Positional arguments from the address.
            **kwargs: Keyword arguments from the address, the document's slug
                among them.

        Returns:
            The comparison page.

        Raises:
            Http404: When the document has fewer than two published versions,
                or ``from`` or ``to`` names none of them.
        """
        self.object = self.get_object()
        self.versions: list[Version] = list(
            self.object.versions.published()
            .with_replaced_at()
            .order_by("-published_at")
        )
        if len(self.versions) < 2:
            raise Http404(_("No version found"))
        self.comparison = Comparison.of(self.pick("from"), self.pick("to"))
        return self.render_to_response(self.get_context_data(object=self.object))

    def pick(self, name: str) -> Version:
        """Return the published version a parameter names.

        Args:
            name: The query parameter, ``from`` or ``to``.

        Returns:
            The version of this document published under that number.

        Raises:
            Http404: When the parameter is missing or names no published version.
        """
        number = self.request.GET.get(name)
        for version in self.versions:
            if version.number == number:
                return version
        raise Http404(_("No version found"))

    def get_page_lead(self):
        """Say which two versions are compared."""
        return _("Changes from v%(older)s to v%(newer)s") % {
            "older": self.comparison.older.number,
            "newer": self.comparison.newer.number,
        }

    def get_breadcrumbs(self):
        """Return the document, then "Compare versions"."""
        return [
            {
                "text": self.object.name,
                "href": reverse("mvp_compliance:document", args=[self.object.slug]),
            },
            {"text": _("Compare versions")},
        ]

    def get_context_data(self, **kwargs):
        """Add the comparison and the two pickers' choices."""
        context = super().get_context_data(**kwargs)
        context["comparison"] = self.comparison
        context["versions"] = self.versions
        older, newer = self.comparison.older, self.comparison.newer
        same = older.pk == newer.pk
        # Newest first, so what is older than the newer one follows it. The two
        # lists never offer a pair that makes no sense: a "from" at or after the
        # "to", which the page would swap, or a version with itself unless that is
        # what was asked for.
        position = {version.pk: index for index, version in enumerate(self.versions)}
        after_newer = position[newer.pk] + (0 if same else 1)
        up_to_older = position[older.pk] + (1 if same else 0)
        context["from_versions"] = self.versions[after_newer:]
        context["to_versions"] = self.versions[:up_to_older]
        context["sides"] = [("older", older), ("newer", newer)]
        return context


class AccountAreaMixin(LoginRequiredMixin):
    """What the pages in the account area share: a 404 without it, and the trail.

    A page using it answers "not found" in a project that mounts no account
    area, before the sign-in check, so an anonymous visitor to such a project is
    told there is no page rather than sent to sign in for one. The trail is
    "Account Center", then the page.

    Attributes:
        requires_allauth: Whether the page also answers "not found" without
            django-allauth's account app, which it asks the person to confirm
            who they are with.
        page_title: The page's own title, the last step of the trail. Each
            page sets it.
    """

    requires_allauth = False
    page_title: Any

    def dispatch(
        self, request: HttpRequest, *args: Any, **kwargs: Any
    ) -> HttpResponseBase:
        """Answer "not found" without the account area, or without allauth if needed.

        Args:
            request: The request being handled.
            *args: Passed on to the view.
            **kwargs: Passed on to the view.

        Returns:
            The view's response.

        Raises:
            Http404: When ``account-center`` does not reverse, or the page needs
                ``allauth.account`` and it is not installed.
        """
        try:
            reverse("account-center")
        except NoReverseMatch:
            raise Http404(_("No account area")) from None
        if self.requires_allauth and not apps.is_installed("allauth.account"):
            raise Http404(_("No confirmation page"))
        return super().dispatch(request, *args, **kwargs)

    def get_breadcrumbs(self):
        """Return "Account Center" linking to the area, then the page's title."""
        return [
            {"text": _("Account Center"), "href": reverse("account-center")},
            {"text": self.page_title},
        ]


class AgreedDocumentsView(AccountAreaMixin, MVPTemplateView):
    """The signed-in person's own list of what they agreed to, in the account area.

    One entry per document people agree to, with the versions this person
    accepted under it, newest first. Takes nothing from the address that could
    name another person, and writes nothing. Not found in a project that mounts
    no account area.
    """

    http_method_names = ["get", "head"]
    template_name = "mvp_compliance/agreed_documents.html"
    #: How many of a document's accepted versions are shown before the rest
    #: are folded away. One more than this is shown in full, so that a single
    #: version is never folded on its own.
    shown_first = 3
    page_title = gettext_lazy("Documents you agreed to")
    page_lead = gettext_lazy(
        "Each version you accepted on this site, and the date you accepted it. "
        "Open a version to read it exactly as it was."
    )

    def get_context_data(self, **kwargs):
        """Add the person's entries."""
        context = super().get_context_data(**kwargs)
        context["entries"] = self.get_entries()
        return context

    def get_entries(self) -> list[dict]:
        """Group the person's acceptances into one entry per document.

        Returns:
            One dict per document, in the document's name order, with the
            ``document``, the acceptances ``shown`` and the ``earlier`` ones
            folded away, and ``newer``: the version in force when none of the
            person's acceptances of the document is of it, otherwise ``None``,
            and ``since``: the newest version they accepted, to compare with
            ``newer``, set whenever ``newer`` is. It is read on each request, in
            one query for the whole page, and a person with no acceptances costs
            no such query.
        """
        acceptances = Acceptance.objects.for_person(
            self.request.user
        ).of_agreed_documents()
        entries: dict[int, dict] = {}
        for acceptance in acceptances:
            document = acceptance.version.document
            entry = entries.setdefault(
                document.pk,
                {"document": document, "accepted": [], "newer": None, "since": None},
            )
            entry["accepted"].append(acceptance)
        in_force = {
            version.document_id: version
            for version in Version.objects.current().filter(document__in=list(entries))
        }
        for pk, entry in entries.items():
            accepted = entry.pop("accepted")
            current = in_force.get(pk)
            if current and all(
                acceptance.version_id != current.pk for acceptance in accepted
            ):
                entry["newer"] = current
                # Newest first, so the first is the last wording they agreed to.
                entry["since"] = accepted[0].version
            fold = len(accepted) > self.shown_first + 1
            entry["shown"] = accepted[: self.shown_first] if fold else accepted
            entry["earlier"] = accepted[self.shown_first :] if fold else []
        return list(entries.values())


@method_decorator(csrf_protect, name="dispatch")
class AgreementView(LoginRequiredMixin, MVPTemplateView):
    """The page that asks a signed-in person to agree to what is outstanding.

    Lists every document outstanding for them, each with a link to its version
    in force and a toggle, and takes all the answers in one submission. A
    submission records the versions agreed to, asks again what is outstanding
    and sends the person on to ``next`` only when the stored acceptances leave
    nothing required. A document is required when it is enforced. Opening the
    page records nothing, and the page stops nobody from going elsewhere.

    A reader whose language has live translations is shown them, with one notice
    that they are translations and the original governs, and each acceptance
    made from such a page keeps the language and the notice (FS-016 US-2).
    """

    template_name = "mvp_compliance/agreement.html"
    page_title = gettext_lazy("Documents to agree to")
    #: The name of the parameter that carries the address to go on to.
    redirect_field_name = "next"
    #: What the submitted page showed in translation: the notice and the language.
    #: ``None`` while the page showed only the original. Set before
    #: ``record_agreed()`` is called, so an override that does not call ``super()``
    #: can pass it on to ``Acceptance.objects.record_many()`` itself.
    shown: TranslationShown | None = None

    def get_breadcrumbs(self):
        """Show the page's own title as the whole trail."""
        return [{"text": self.page_title}]

    def get_page_lead(self):
        """Say what agreeing is for, according to whether anything is required."""
        if any(not entry["optional"] for entry in self.entries):
            return _(
                "Documents marked required need your agreement before you continue."
            )
        return _("Agreeing is optional.")

    def is_optional(self, document: Document) -> bool:
        """Say whether the person may go on without agreeing to ``document``.

        A document is optional when it is not enforced. A project's own view
        may override this to make a document that is not enforced required.
        It must not make an enforced one optional on a site that has switched
        the check on: the check asks ``Document.objects.enforced_outstanding_for()``
        and never the view, so the two would send the person round in a loop.

        Args:
            document: An outstanding document.

        Returns:
            Whether agreeing to ``document`` is optional.
        """
        return not document.enforced

    def get_entries(self, reader: ReaderLanguage | None = None) -> list[dict]:
        """Read what is outstanding for the signed-in person, required first.

        Args:
            reader: The language to show the documents in. The language the
                request is served in when not given.

        Returns:
            One dict per outstanding document, in the order the document pages
            list them, holding its ``document``, the ``version`` in force,
            whether agreeing is ``optional``, and the ``changes``: the versions
            published since the one the person last accepted that carry a
            summary, newest first, and the ``since`` version: the newest the
            person accepted, to compare with ``version``, ``None`` when they
            never accepted one. Each also holds the live ``translation`` of the
            ``version`` in the reader's language, or ``None``, the ``shown``
            translations as ``{version pk: translation pk}`` for it and for each
            of its ``changes``, and ``original_url``, the address of the original
            while the page shows a translation somewhere, else empty. Each change
            carries ``shown_summary``, ``summary_language`` and
            ``summary_untranslated``. Four queries whatever the number of
            documents, and one more while the reader has translations to read.
        """
        documents = list(
            Document.objects.outstanding_for(self.request.user)
            .in_force()
            .order_by("name")
        )
        changes: dict[int, list[Version]] = {}
        since: dict[int, Version] = {}
        if documents:
            accepted = (
                Acceptance.objects.for_person(self.request.user)
                .filter(version__document__in=documents)
                .select_related("version")
                .order_by("-version__published_at")
            )
            for acceptance in accepted:
                since.setdefault(acceptance.version.document_id, acceptance.version)
            summarised = (
                Version.objects.published()
                .since_last_accepted_by(self.request.user)
                .filter(document__in=documents)
                .exclude(summary="")
                .order_by("-published_at")
            )
            for version in summarised:
                changes.setdefault(version.document_id, []).append(version)
        entries = [
            {
                "document": document,
                "version": document.current_versions[0],
                "optional": self.is_optional(document),
                "changes": changes.get(document.pk, []),
                "since": since.get(document.pk),
            }
            for document in documents
        ]
        self.attach_translations(entries, reader or ReaderLanguage.active())
        return sorted(entries, key=lambda entry: entry["optional"])

    def attach_translations(self, entries: list[dict], reader: ReaderLanguage) -> None:
        """Add to each entry the translations that serve ``reader``.

        One read for every version in force and every listed change together.

        Args:
            entries: The entries ``get_entries()`` is building.
            reader: The language the documents are shown in.
        """
        changes = [change for entry in entries for change in entry["changes"]]
        found = reader.lookup([entry["version"] for entry in entries] + changes)
        for entry in entries:
            translation = found.get(entry["version"].pk)
            entry["translation"] = translation
            entry["shown"] = (
                {entry["version"].pk: translation.pk} if translation else {}
            )
            for change in entry["changes"]:
                row = found.get(change.pk)
                translated = row if row is not None and row.summary else None
                summary = cast(Any, change)
                summary.shown_summary = (
                    translated.summary if translated else change.summary
                )
                summary.summary_language = translated.language if translated else ""
                if translated:
                    entry["shown"][change.pk] = translated.pk
        shows = self.shows_translation(entries)
        for entry in entries:
            entry["original_url"] = self.get_original_address(entry) if shows else ""
            for change in entry["changes"]:
                cast(Any, change).summary_untranslated = (
                    shows and not change.summary_language
                )

    @staticmethod
    def shows_translation(entries: list[dict]) -> bool:
        """Say whether a page listing ``entries`` shows translated text.

        Args:
            entries: The entries the page draws.

        Returns:
            Whether the link to any version in force leads to a translation, or
            any listed change has a translated summary.
        """
        return any(bool(entry["shown"]) for entry in entries)

    @staticmethod
    def get_original_address(entry: dict) -> str:
        """Return the address of the original of an entry's version in force.

        Args:
            entry: An entry from ``get_entries()``.

        Returns:
            The document's page for that version, asking for the original.
        """
        address = reverse("mvp_compliance:document", args=[entry["document"].slug])
        query = urlencode({"version": entry["version"].number, "original": "1"})
        return f"{address}?{query}"

    @staticmethod
    def sign(entries: list[dict]) -> str:
        """Write down which translations a page drew, for the page to submit.

        Args:
            entries: The entries the page draws.

        Returns:
            ``<version pk>:<translation pk>`` pairs joined by commas, empty while
            the page shows only the original.
        """
        return ",".join(
            f"{version}:{row}"
            for entry in entries
            for version, row in entry["shown"].items()
        )

    @staticmethod
    def read_signature(text: str) -> dict[int, int] | None:
        """Read the translations a submitted page says it drew.

        Args:
            text: The submitted ``shown`` value.

        Returns:
            The translation's primary key by version primary key, and ``None``
            when the text is not a list of such pairs.
        """
        pairs: dict[int, int] = {}
        for part in text.split(",") if text else []:
            version, _, row = part.partition(":")
            if not (version.isdecimal() and row.isdecimal()):
                return None
            try:
                pairs[int(version)] = int(row)
            except ValueError:
                # A run of digits too long for int() is not a primary key either.
                return None
        return pairs

    @staticmethod
    def is_changed(entry: dict, drawn: dict[int, int] | None) -> bool:
        """Say whether an entry's translations differ from those a page drew.

        Args:
            entry: An entry from ``get_entries()``.
            drawn: What the submitted page says it drew, ``None`` when that
                cannot be read.

        Returns:
            Whether the version in force or a listed change is now shown in a
            different translation, or in none where one was drawn or the other
            way round.
        """
        if drawn is None:
            return True
        own = {entry["version"].pk, *(change.pk for change in entry["changes"])}
        shown: dict[int, int] = entry["shown"]
        return {pk: row for pk, row in drawn.items() if pk in own} != shown

    @staticmethod
    def get_shown(
        entries: list[dict], reader: ReaderLanguage, drew_translation: bool = False
    ) -> TranslationShown | None:
        """Work out what a page listing ``entries`` showed in translation.

        Args:
            entries: The entries the page draws, in the order it draws them.
            reader: The language the page was drawn in.
            drew_translation: Whether the page the person submitted drew any
                translation, including one of an entry left out of ``entries``
                because it has since changed. Such a page carried the notice for
                every document on it.

        Returns:
            The notice and the language of the first translated text, with the
            language of each version whose own text was translated, and ``None``
            while the page showed only the original. When the only translation
            it drew has since changed, the language is the one the page was
            drawn in.
        """
        languages: dict[int, str] = {}
        first = ""
        for entry in entries:
            if entry["translation"]:
                language = entry["translation"].language
                languages[entry["version"].pk] = language
                first = first or language
            for change in entry["changes"]:
                first = first or change.summary_language
        if not first and drew_translation and reader.candidates:
            first = reader.candidates[0]
        if not first:
            return None
        return TranslationShown(
            TranslationNotice.for_agreement(reader).text, first, languages
        )

    def get_destination(self) -> str:
        """Return the address to send the person on to.

        Returns:
            The ``next`` value of the submission or the query string when it
            stays on this site and is not this page, otherwise the address
            named by ``MVP_COMPLIANCE_AGREEMENT_REDIRECT_URL``, ``/`` when the
            project sets none.
        """
        destination: str = self.request.POST.get(
            self.redirect_field_name, self.request.GET.get(self.redirect_field_name, "")
        )
        if url_has_allowed_host_and_scheme(
            destination,
            allowed_hosts={self.request.get_host()},
            require_https=self.request.is_secure(),
        ) and not self.is_own_address(destination):
            return destination
        return resolve_url(agreement_redirect_url())

    def is_own_address(self, destination: str) -> bool:
        """Say whether ``destination``, read from this page, is this page.

        Args:
            destination: An address on this site, as the person's browser
                would follow it from the page.

        Returns:
            Whether it names this page's path, however it is written: with a
            query string, without the trailing slash, percent-encoded, or as
            ``.`` or a bare query string.
        """
        own: str = self.request.path
        path = unquote(urlsplit(urljoin(own, destination)).path)
        # Resolved again once decoded: a browser reads ``%2e`` as a dot segment.
        path = urlsplit(urljoin(own, path)).path
        return path.rstrip("/") == own.rstrip("/")

    def record_agreed(self, versions: list[Version]) -> None:
        """Record the signed-in person's acceptance of ``versions``.

        The one place the page writes, and the one a project's own view
        overrides to change how an agreement is stored.

        The language and the notice the page showed, ``self.shown``, are recorded
        with each acceptance. An override that does not call ``super()`` passes
        ``shown=self.shown`` to ``Acceptance.objects.record_many()`` itself.

        Args:
            versions: The versions the person agreed to.
        """
        Acceptance.objects.record_many(
            self.request.user, versions, request=self.request, shown=self.shown
        )

    def get(self, request, *args, **kwargs):
        """Send a person on when nothing is required, otherwise draw the page.

        Nothing outstanding sends the person on. So does nothing required when
        the request carries ``next``, whatever its value: they were on their way
        somewhere and are not held up over a document they may leave. Without
        ``next``, a person with only optional documents outstanding is shown
        the page and can accept them.
        """
        self.entries = self.get_entries()
        required = any(not entry["optional"] for entry in self.entries)
        if not required and (
            not self.entries or self.redirect_field_name in request.GET
        ):
            return HttpResponseRedirect(self.get_destination())
        return super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        """Record what was agreed to, then go on or ask again.

        A submitted version is honoured only when it is the version in force of
        a document outstanding for this person. Whether the person is sent on
        is read from the stored acceptances after the write, never from the
        submission. When the write fails, nothing of it is kept, the failure
        is logged and the page is drawn again with the toggles that were on.
        When a version was replaced, or a document published, since the page
        was drawn, the page is drawn again as ``changed`` rather than
        ``missing``. So it is for a document whose translation, or the
        translation of one of its listed summaries, is not the one the page
        drew: nothing is recorded for it. The ``reading`` and ``shown`` fields
        say what the page drew, and a page that submits neither is taken to have
        shown the original. Only the language and notice the server works out
        from them are recorded, never the values submitted.
        """
        submitted = set(request.POST.getlist("agree"))
        listed = set(request.POST.getlist("listed"))
        reader = ReaderLanguage.submitted(request.POST.get("reading", ""))
        drawn = self.read_signature(request.POST.get("shown", "")) if reader else None
        self.entries = self.get_entries(reader or ReaderLanguage.active())
        unchanged = [
            entry for entry in self.entries if not self.is_changed(entry, drawn)
        ]
        changed = len(unchanged) < len(self.entries) or any(
            str(entry["version"].pk) not in listed for entry in self.entries
        )
        agreed = [
            entry["version"]
            for entry in unchanged
            if str(entry["version"].pk) in submitted
        ]
        on_page = {
            pk
            for entry in self.entries
            for pk in (entry["version"].pk, *(change.pk for change in entry["changes"]))
        }
        drew_translation = any(pk in on_page for pk in drawn or {})
        self.shown = (
            self.get_shown(unchanged, reader, drew_translation) if reader else None
        )
        if agreed:
            try:
                with transaction.atomic():
                    self.record_agreed(agreed)
            except (DatabaseError, RecordError):
                logger.exception(
                    "The agreement of user %s was not recorded", request.user.pk
                )
                self.entries = self.get_entries()
                return self.render_to_response(self.get_context_data(failed=True))
        self.entries = self.get_entries()
        # A database that ignores conflicts can drop a row without raising, so what
        # was agreed to is asked for again rather than assumed written.
        unrecorded = [
            entry["version"].pk for entry in self.entries if entry["version"] in agreed
        ]
        if unrecorded:
            logger.error(
                "The agreement of user %s was not recorded for versions %s",
                request.user.pk,
                unrecorded,
            )
            return self.render_to_response(self.get_context_data(failed=True))
        if all(entry["optional"] for entry in self.entries):
            return HttpResponseRedirect(self.get_destination())
        return self.render_to_response(
            self.get_context_data(changed=changed, missing=not changed)
        )

    def get_context_data(self, **kwargs):
        """Add the entries, each with its toggle's attributes, and the destination."""
        context = super().get_context_data(**kwargs)
        kept = set(self.request.POST.getlist("agree")) if context.get("failed") else ()
        for entry in self.entries:
            entry["field"] = {
                "name": "agree",
                "value": entry["version"].pk,
                "id": f"agree-{entry['document'].slug}",
            }
            if not entry["optional"]:
                entry["field"]["data-required"] = True
                entry["field"]["aria-required"] = "true"
                if context.get("missing"):
                    # Still outstanding after the submission, so this toggle
                    # was off. Points at the message that says why.
                    entry["field"]["aria-invalid"] = "true"
                    entry["field"]["aria-describedby"] = "agreement-missing"
            if str(entry["version"].pk) in kept:
                entry["field"]["checked"] = True
        reader = ReaderLanguage.active()
        shows = self.shows_translation(self.entries)
        context["entries"] = self.entries
        context["shows_translation"] = shows
        context["notice"] = TranslationNotice.for_agreement(reader) if shows else None
        context["reading_code"] = reader.served
        context["shown_signature"] = self.sign(self.entries)
        context["required_count"] = sum(not entry["optional"] for entry in self.entries)
        context["destination"] = self.get_destination()
        context["redirect_field_name"] = self.redirect_field_name
        return context


@method_decorator(csrf_protect, name="dispatch")
@method_decorator(never_cache, name="dispatch")
@method_decorator(reauthentication_required, name="get")
@method_decorator(reauthentication_required, name="post")
class PersonalDataView(AccountAreaMixin, MVPTemplateView):
    """The signed-in person's own page for downloading a copy of their data.

    Says what the download is and gathers nothing until the person asks for
    it. Takes the person's identity through django-allauth's own
    confirmation page before it shows anything. Takes nothing from the address
    that could name another person. Not found in a project that mounts no
    account area or does not install ``allauth.account``.
    """

    template_name = "mvp_compliance/personal_data.html"
    requires_allauth = True
    page_title = gettext_lazy("Your data")
    page_lead = gettext_lazy(
        "Download a copy of the records this site lists about you, as a single file."
    )

    #: How large a copy grows in memory before it is spooled to disk.
    spool_bytes = 10 * 1024 * 1024

    def get_kinds(self) -> list[PersonalData]:
        """Return the kinds a copy holds: the project's, then the package's own.

        Returns:
            The declared kinds in order, ending with the agreements.
        """
        return [*(get_personal_data() or []), AgreementsPersonalData()]

    def get_context_data(self, **kwargs):
        """Add whether any declared kind holds files, which the page promises."""
        context = super().get_context_data(**kwargs)
        context["holds_files"] = any(
            isinstance(field, models.FileField)
            for kind in get_personal_data() or []
            if kind.model is not None
            for field in (kind.model._meta.get_field(name) for name in kind.fields)
        )
        return context

    def copy_failed(self, file: IO[Any], kind: str):
        """Close the half-made copy, log what failed and draw the page again.

        Args:
            file: The temporary file the copy was being written to.
            kind: The kind that failed, or ``"the copy"`` for anything else.

        Returns:
            The page with its alert, as a ``500``.
        """
        file.close()
        logger.exception(
            "The copy for user %s could not be made: %s failed",
            self.request.user.pk,
            kind,
        )
        return self.render_to_response(self.get_context_data(failed=True), status=500)

    def post(self, request, *args, **kwargs):
        """Make the person's copy and hand it over as a download.

        Nothing is stored: the copy is built in a temporary file that the
        response closes once it has been sent.
        """
        made_at = timezone.now()
        file = tempfile.SpooledTemporaryFile(max_size=self.spool_bytes)  # noqa: SIM115
        try:
            copy = PersonalDataCopy(
                request.user,
                PersonalDataCopy.collect(request.user, self.get_kinds()),
                made_at,
                MVP_CONFIG["layout"]["sidebar"].get("title") or request.get_host(),
                MVP_CONFIG["theme"]["default"],
            )
            copy.write(file)
        except PersonalDataError as error:
            return self.copy_failed(file, error.kind)
        except Exception:
            # Whatever else fails, the person gets the same alert and no half-made file.
            return self.copy_failed(file, "the copy")
        file.seek(0)
        made_on = site_local_time(made_at).date()
        response = FileResponse(
            file,
            as_attachment=True,
            filename=f"copy-of-your-data-{made_on:%Y-%m-%d}.zip",
            content_type="application/zip",
        )
        # A receiver that fails is the project's own fault and never costs the
        # person their copy, so it is logged and the download goes ahead.
        for receiver, result in personal_data_copied.send_robust(
            sender=PersonalDataView,
            user=request.user,
            kinds=[section.key for section in copy.sections],
        ):
            if isinstance(result, Exception):
                logger.error(
                    "%r failed on the copy for user %s",
                    receiver,
                    request.user.pk,
                    exc_info=result,
                )
        return response


@method_decorator(csrf_protect, name="dispatch")
@method_decorator(never_cache, name="dispatch")
@method_decorator(transaction.non_atomic_requests, name="dispatch")
@method_decorator(reauthentication_required, name="get")
@method_decorator(reauthentication_required, name="post")
class DeleteAccountView(AccountAreaMixin, MVPTemplateView):
    """The signed-in person's own page for deleting their account.

    Lists what will be deleted and what is kept, and asks the person to type
    their email address, or their username without one. Takes the person's
    identity through django-allauth's own confirmation page first. Takes nothing
    from the address that could name another person. Not found in a project
    that mounts no account area or does not install ``allauth.account``.
    """

    template_name = "mvp_compliance/delete_account.html"
    requires_allauth = True
    page_title = gettext_lazy("Delete your account")
    page_lead = gettext_lazy("Delete your account and the records listed below.")

    def get_context_data(self, **kwargs):
        """Add what is deleted, what is kept and the form.

        The agreements are kept while acceptances survive the removal of an
        account, and are listed as deleted when they do not.
        """
        context = super().get_context_data(**kwargs)
        sections = list(get_personal_data() or [])
        if acceptances_survive_account_removal():
            context["kept"] = AgreementsPersonalData()
        else:
            sections.append(AgreementsPersonalData())
        context["sections"] = sections
        context["form"] = kwargs.get("form") or self.get_form()
        context["account_center_url"] = reverse("account-center")
        try:
            context["copy_url"] = reverse("mvp_compliance:personal-data")
        except NoReverseMatch:
            context["copy_url"] = None
        return context

    def get_form(self, data=None):
        """Ask for the account's email address, or its username without one."""
        user = self.request.user
        email = getattr(user, user.get_email_field_name(), "")
        return DeleteAccountForm(
            data, expected=email or user.get_username(), asks_username=not email
        )

    def post(self, request, *args, **kwargs):
        """Delete the account once the person has typed their address.

        Nothing is deleted unless every kind and the account itself go, in one
        transaction. A failure is logged with the kind that failed, and the
        page is shown again with an alert while the person stays signed in.
        """
        form = self.get_form(request.POST)
        if not form.is_valid():
            return self.render_to_response(self.get_context_data(form=form))
        user = request.user
        kinds = get_personal_data() or []
        subject = Acceptance.subject_of(user)
        try:
            deleted = delete_account(user, kinds)
        except AccountDeletionError as error:
            logger.exception(
                "The account of user %s could not be deleted: %s failed",
                user.pk,
                error.kind,
            )
            return self.render_to_response(
                self.get_context_data(failed=True), status=500
            )
        logout(request)
        if deleted:
            # After the commit, so a project's receiver never hears of a deletion
            # that an outer transaction later rolls back.
            transaction.on_commit(
                lambda: self.announce(user, subject, [kind.key for kind in kinds])
            )
        return HttpResponseRedirect(reverse("mvp_compliance:account-deleted"))

    def announce(self, user, subject: str, kinds: list[str]) -> None:
        """Tell the project the account is gone, logging any receiver that fails.

        A receiver that fails is the project's own fault and never undoes the
        deletion or changes what the person is shown.
        """
        for receiver, result in account_deleted.send_robust(
            sender=DeleteAccountView, user=user, subject=subject, kinds=kinds
        ):
            if isinstance(result, Exception):
                logger.error(
                    "A receiver of account_deleted failed: %r",
                    receiver,
                    exc_info=result,
                )


@method_decorator(login_not_required, name="dispatch")
class AccountDeletedView(MVPTemplateView):
    """The page a person sees once their account has been deleted.

    Public, since the person who reaches it no longer has an account, and it
    stays so under ``LoginRequiredMiddleware``.
    """

    template_name = "mvp_compliance/account_deleted.html"
    page_title = gettext_lazy("Your account has been deleted")

    def get_context_data(self, **kwargs):
        """Add where the link back to the site goes."""
        context = super().get_context_data(**kwargs)
        context["site_url"] = resolve_url(settings.LOGOUT_REDIRECT_URL or "/")
        return context
