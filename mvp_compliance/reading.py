"""Reading a document in the reader's own language."""

from collections.abc import Iterable
from dataclasses import dataclass

from django.utils.translation import get_language

from mvp_compliance.models import Translation, main_language, offered_languages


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
        return cls(get_language() or main_language())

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
        if not code or code == main_language():
            return cls(main_language())
        if code in dict(offered_languages()):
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
        offered = dict(offered_languages())
        general = self.code.split("-")[0]
        return tuple(dict.fromkeys(c for c in (self.code, general) if c in offered))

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
