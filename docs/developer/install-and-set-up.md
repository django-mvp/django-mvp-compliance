# How to install and set up the package

This takes a django-mvp project from nothing to documents served as pages, and shows where
the optional parts are switched on. It needs a project that already runs django-mvp.

1. Install the package. Add the `personal-data` extra when you will give a person a copy of their
   data or let them delete their account:

   ```bash
   pip install django-mvp-compliance
   pip install "django-mvp-compliance[personal-data]"
   ```

   It needs Python 3.12 or later and Django 5.2, 6.0 or 6.1.

2. Add it to `INSTALLED_APPS`, beside django-mvp's own apps. The pages are drawn with
   django-mvp's layout, so `mvp_layout` must be installed too: without it the first document page
   raises `TemplateDoesNotExist: cotton/layout/toggle.html`.

   ```python
   INSTALLED_APPS = [
       # ... django-mvp and its apps, including "mvp_layout" ...
       "mvp_compliance",
   ]
   ```

3. Create the tables:

   ```bash
   python manage.py migrate
   ```

4. Mount the package's URLs. The account area's own pages, such as the list of documents a person
   agreed to, need django-mvp's URLs mounted as well:

   ```python
   urlpatterns = [
       path("legal/", include("mvp_compliance.urls")),
       path("", include("mvp.urls")),
   ]
   ```

   A document with the slug `privacy-policy` is then at `/legal/privacy-policy/`, and you link to
   it with `{% url 'mvp_compliance:document' 'privacy-policy' %}`.

5. Run `python manage.py check`. It reports any setting or declaration that cannot work. Every
   setting and check is in the [settings reference](../reference/settings.md).

6. Sign in to the admin and write the first document. See [writing and publishing](../authoring.md).

What you have so far serves documents and records agreements. Each of these is a separate step:

| To | See |
|---|---|
| Stop a signed-in person who has not agreed | [Enforcement](../enforcement.md) |
| Let readers read a document in their own language | [How to offer a document in your readers' languages](offer-a-document-in-your-readers-languages.md) |
| Give a person a copy of their data | [Declare what the project holds about a person](../how-to/declare-what-the-project-holds-about-a-person.md) |
| Let a person delete their account | [Delete an account](../how-to/delete-an-account.md) |
| Send an email when a version is published | [Announcing a publication](../announcing.md) |
