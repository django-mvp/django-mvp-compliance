# How to offer a document in your readers' languages

A reader sees a document in their own language wherever a live translation exists, with a notice
that it is a translation and a link to the original, which governs. A reader in any other language
sees the original. This page sets that up. The package adds no language switcher: a reader's
language is the one Django has active for the request.

1. Tell Django which languages the site offers. The translations a site offers are its
   `LANGUAGES` other than its main language, `LANGUAGE_CODE`, and a site that sets neither offers
   none:

   ```python
   LANGUAGE_CODE = "en"
   LANGUAGES = [("en", "English"), ("de", "German")]
   ```

2. Make Django pick the reader's language. `LocaleMiddleware` does it from the browser's
   language or a chosen one; use it or whatever your project already uses, and keep it after
   `SessionMiddleware`:

   ```python
   MIDDLEWARE = [
       ...,
       "django.contrib.sessions.middleware.SessionMiddleware",
       "django.middleware.locale.LocaleMiddleware",
       ...,
   ]
   ```

3. Lock the version for translation, or publish it. A version that is still a draft has no
   translations, because nothing is fixed yet to translate. Locking needs the `publish_version`
   permission and is a link on the draft's page: see
   [locking a version for translation](../authoring.md#locking-a-version-for-translation).

4. Open the version's page in the admin. Under **Translations** each offered language has a row.
   Use **Add** on a language, write the translation and its summary, and save. It starts as a
   draft. See [translating a version](../authoring.md#translating-a-version).

5. Put the translation live from its preview page. This needs the `publish_translation`
   permission. A translation put live on a version that is not yet published is served once that
   version is published.

6. Check it. Open `/legal/privacy-policy/` with German as the active language. The page shows the
   German wording under a notice that says it is a translation and that the original governs.
   Follow the notice's link, the same address with `?original=1`, to read the original, and the
   link there back to the translation.

## What a reader in another language sees

Nothing changes. With no live translation in a language that fits the reader, the page shows the
original without a notice. A reader in `de-at` is served a `de` translation when no `de-at` one
is live.

## Agreeing while reading a translation

A person who agrees on a page that showed a translation agrees to the version itself, which is
what governs. The acceptance also keeps the language they read in and the words of the notice
they were shown. Everything the page asks for and records is described in
[Pages](../pages.md#reading-in-your-own-language).

## What stays in the original

Comparing two versions compares the originals.
