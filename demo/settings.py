"""Settings for the demo project.

Demonstration target, never deployed. It runs on the development server so the
components can be looked at in a browser while they are being built.
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = "django-insecure-example-project-only"

DEBUG = True

# The development server is reached over the network by hostname, not only at
# localhost. DEBUG auto-allows localhost and nothing else, so a bare list here
# answers any other hostname with 400 Bad Request.
ALLOWED_HOSTS = ["*"]

# The development server speaks plain HTTP. A cookie marked Secure is discarded
# by the browser, which leaves GET pages rendering perfectly while every form
# post comes back 403.
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

# django-mvp-accounts comes ahead of allauth and mvp: it replaces templates
# both of them ship, so the sign-in page and allauth's account pages are drawn
# in the shell. Listed after either, its versions are never reached.
INSTALLED_APPS = [
    "mvp_accounts",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sites",
    "mvp",
    "object_preferences",
    "mvp_sphinx",
    "daisy_cotton",
    "mvp_layout",
    "easy_icons",
    "crispy_forms",
    "mvp_forms",
    "django_filters",
    "flex_menu",
    "django_cotton",
    "allauth",
    "allauth.account",
    "mvp_compliance",
    "demo.users",
    "demo",
]

AUTH_USER_MODEL = "users.User"

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "mvp.middleware.PreferencesMiddleware",
    "mvp_compliance.middleware.AgreementMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "allauth.account.middleware.AccountMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "demo.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "mvp.context_processors.mvp_config",
            ],
        },
    },
]

WSGI_APPLICATION = "demo.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "demo.sqlite3",
    }
}

CRISPY_ALLOWED_TEMPLATE_PACKS = ["daisyui"]
CRISPY_TEMPLATE_PACK = "daisyui"

# django-mvp's error pages name icons. Without a configured renderer, a
# permission refusal in the admin raises while rendering its own 403 page and
# the reader gets a server error instead of being told they cannot do that.
EASY_ICONS = {
    "default": {
        "renderer": "easy_icons.renderers.ProviderRenderer",
        "config": {"tag": "i"},
        "packs": ["mvp.utils.BS5_ICONS"],
    }
}

# The documents the demo's pages link to. `migrate` creates them; `seed_demo`
# gives the first three their wording. The accessibility statement is left
# without a version, to show a declared document waiting for its first one.
MVP_COMPLIANCE_DOCUMENTS = {
    "privacy-policy": "Privacy policy",
    "terms-of-use": "Terms of use",
    "impressum": "Impressum",
    "accessibility-statement": "Accessibility statement",
}

# On, so the demo shows the state a site that wants the address an agreement
# came from would produce. The package's own default is off, because it is
# personal data about somebody who did not ask for it to be kept.
MVP_COMPLIANCE_RECORD_IP_ADDRESS = True

# The account a monitoring service signs in with is never stopped. It is named
# by the value it signs in with, and the demo's accounts sign in with the part
# of the address before the @.
MVP_COMPLIANCE_AGREEMENT_EXEMPT_USERS = ["monitoring.user"]

# django-mvp's shell draws its navigation through flex-menu renderers, and
# rendering any page raises until the host project registers them.
FLEX_MENUS = {
    "renderers": {
        "sidebar": "mvp_sphinx.renderers.SidebarRenderer",
        "dock": "mvp.renderers.MobileFooterNavRenderer",
    }
}

# The title the shell shows beside the brand icon in the sidebar.
MVP_CONFIG = {"layout": {"sidebar": {"title": "django-mvp-compliance"}}}

# django-mvp's sign-in page. Django's own default address is one nothing here
# registers, so a visitor sent to sign in would land on a page that is not there.
LOGIN_URL = "account_login"

# Django's default lands a person who just signed in on /accounts/profile/,
# which nothing here serves.
LOGIN_REDIRECT_URL = "/"

# The demo's accounts are signed in to with their email address or their username.
ACCOUNT_LOGIN_METHODS = {"email", "username"}
AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
    "allauth.account.auth_backends.AuthenticationBackend",
]

STATIC_URL = "/static/"

# The email to the site's users is rendered in a signal receiver, with no request, so its links
# take their address from this site. seed_demo sets its domain.
SITE_ID = 1

# Where the demo's email goes. By default it is printed to the console. Set EMAIL_BACKEND to
# "django.core.mail.backends.smtp.EmailBackend", with EMAIL_HOST and EMAIL_PORT, to send it to a
# mail catcher such as Mailpit instead.
EMAIL_BACKEND = os.environ.get(
    "EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend"
)
EMAIL_HOST = os.environ.get("EMAIL_HOST", "localhost")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "1025"))
DEFAULT_FROM_EMAIL = "legal@example.com"

# Where the files people upload to the demo are stored. Git-ignored.
MEDIA_ROOT = BASE_DIR / "demo_media"
MEDIA_URL = "/media/"

# What the demo holds about a person beyond their agreements. Declaring it is
# what gives the account area its "Your data" page.
MVP_COMPLIANCE_PERSONAL_DATA = [
    "demo.personal_data.Profile",
    "demo.personal_data.Uploads",
]

USE_TZ = True
USE_I18N = True
LANGUAGE_CODE = "en-us"
LANGUAGES = [("en", "English"), ("de", "German"), ("fr", "French")]

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
