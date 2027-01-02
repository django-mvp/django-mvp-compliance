"""Reading a document in the reader's own language."""

from collections.abc import Iterable
from dataclasses import dataclass

from django.utils import translation
from django.utils.translation import get_language
from django.utils.translation import gettext_lazy as _

from mvp_compliance.models import (
    SiteLanguages,
    Translation,
    Version,
)


@dataclass(frozen=True)
class ReaderLanguage:
    """The language a reader reads in, and the translations that serve it.

    Attributes:
        code: The language code, such as ``de`` or ``de-at``.
    """

    code: str

    @classmethod
    def active(cls) -> "ReaderLanguage":
        """Return the language the current request is served in.

        Returns:
            The active language, or the main language while translation is off.
        """
        return cls(get_language() or SiteLanguages.main())

    @classmethod
    def submitted(cls, code: str) -> "ReaderLanguage | None":
        """Return the language a submitted page says it was drawn in.

        Args:
            code: The language code the page submitted. Empty when the page
                did not submit one, which means it showed the original.

        Returns:
            The main language for an empty code or the main language's own code,
            the language for a code the site offers, and ``None`` for any other
            code.
        """
        if not code or code == SiteLanguages.main():
            return cls(SiteLanguages.main())
        if code in dict(SiteLanguages.offered()):
            return cls(code)
        return None

    @property
    def candidates(self) -> tuple[str, ...]:
        """The offered languages that can serve this reader, best first.

        The reader's own code comes before its general language, so ``de-at``
        is served ``de-at`` when it is offered and ``de`` otherwise. The main
        language is never a candidate, since a reader in it is served the
        original.

        Returns:
            The codes, empty while the site offers no language besides the
            main language.
        """
        offered = dict(SiteLanguages.offered())
        general = self.code.split("-")[0]
        return tuple(dict.fromkeys(c for c in (self.code, general) if c in offered))

    @property
    def served(self) -> str:
        """The code a page drawn for this reader submits back.

        Returns:
            The first candidate, which is the language the reader's translations
            are drawn in, and an empty string when there is none.
        """
        return next(iter(self.candidates), "")

    def pick(self, translations: Iterable[Translation]) -> Translation | None:
        """Choose the translation that best serves this reader.

        Args:
            translations: Wordings of one version, in any languages.

        Returns:
            The wording in the earliest candidate language, or ``None`` when
            none is in a candidate language.
        """
        by_language = {
            translation.language: translation for translation in translations
        }
        for code in self.candidates:
            if code in by_language:
                return by_language[code]
        return None

    def lookup(self, versions: Iterable[Version]) -> dict[int, Translation]:
        """Find the wording that serves this reader for each of several versions.

        Args:
            versions: The versions being shown.

        Returns:
            The best live wording by version primary key, read in one query. A
            version with no wording in a candidate language is left out, and
            nothing is read while there is no candidate.
        """
        if not self.candidates:
            return {}
        rows: dict[int, list[Translation]] = {}
        for row in Translation.objects.for_reader(self.candidates).filter(
            version__in=list(versions)
        ):
            rows.setdefault(row.version_id, []).append(row)
        picked = {pk: self.pick(found) for pk, found in rows.items()}
        return {pk: row for pk, row in picked.items() if row is not None}


@dataclass(frozen=True)
class TranslationNotice:
    """The words that tell a reader a text is a translation.

    The text is built once, in the reader's language, and kept as a plain string,
    so the words a page prints and the words an acceptance keeps are the same.

    Attributes:
        original_language: The name of the language the original is in.
        link_label: The words of the link to the original.
        text: The notice.
    """

    original_language: str
    link_label: str
    text: str

    @classmethod
    def for_document(cls, reader: ReaderLanguage) -> "TranslationNotice":
        """Build the notice printed on a document's page.

        Args:
            reader: The language to write it in.

        Returns:
            A notice saying the text is a translation and that the original
            governs.
        """
        with translation.override(reader.code):
            language = SiteLanguages.name(SiteLanguages.main())
            text = str(
                _(
                    "This text is a translation. The original, written in "
                    "%(language)s, is the text that governs."
                )
            )
            return cls(
                language, str(_("Read the original")), text % {"language": language}
            )

    @classmethod
    def for_original(cls, reader: ReaderLanguage, language: str) -> "TranslationNotice":
        """Build the notice printed on an original that has a translation.

        Args:
            reader: The language to write it in.
            language: The code of the language the translation is in.

        Returns:
            A notice saying this is the original and which translation can be
            read instead.
        """
        with translation.override(reader.code):
            original = SiteLanguages.name(SiteLanguages.main())
            text = str(
                _(
                    "This is the original, written in %(language)s. A translation "
                    "in %(translation)s is available."
                )
            )
            return cls(
                original,
                str(_("Read the translation")),
                text
                % {"language": original, "translation": SiteLanguages.name(language)},
            )

    @classmethod
    def for_agreement(cls, reader: ReaderLanguage) -> "TranslationNotice":
        """Build the notice printed on the page where documents are agreed to.

        Args:
            reader: The language to write it in.

        Returns:
            A notice saying some documents are shown in translation, that what
            is agreed to is the original, and which link opens it.
        """
        with translation.override(reader.code):
            language = SiteLanguages.name(SiteLanguages.main())
            link_label = str(_("Read the original"))
            text = str(
                _(
                    "Some of the documents below are shown in translation. What "
                    "you agree to is the original, written in %(language)s. "
                    "Use “%(link)s” beside a document to read it."
                )
            )
            return cls(
                language, link_label, text % {"language": language, "link": link_label}
            )
