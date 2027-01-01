"""Django settings for testing django-mvp-compliance."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = "django-insecure-test-key-for-mvp-compliance-tests-only"

DEBUG = True

ALLOWED_HOSTS = ["localhost", "127.0.0.1", "testserver"]

# django-mvp and the apps it composes. Nothing here is optional: the components
# in this package render daisyUI markup that django-mvp's stylesheet and
# templates supply, and django-mvp itself depends on the rest.
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "mvp",
    "object_preferences",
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
    "tests.users",
    "tests",
]

AUTH_USER_MODEL = "users.User"

# Every factory user hashes a password; the fastest hasher keeps the suite short.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "mvp.middleware.PreferencesMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "allauth.account.middleware.AccountMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "tests.urls"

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

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

CRISPY_ALLOWED_TEMPLATE_PACKS = ["daisyui"]
CRISPY_TEMPLATE_PACK = "daisyui"

# django-mvp's error pages name icons, and without a renderer a refused request
# raises ImproperlyConfigured instead of returning its 403.
EASY_ICONS = {
    "default": {
        "renderer": "easy_icons.renderers.ProviderRenderer",
        "config": {"tag": "i"},
        "packs": ["mvp.utils.BS5_ICONS"],
    }
}

# django-mvp's shell draws its navigation through flex-menu renderers, and
# rendering any page raises until the host project registers them.
FLEX_MENUS = {
    "renderers": {
        "sidebar": "mvp.renderers.SidebarRenderer",
        "dock": "mvp.renderers.MobileFooterNavRenderer",
    }
}

# A page behind LoginRequiredMixin sends an anonymous visitor to the sign-in page
# django-mvp mounts with its URLs.
LOGIN_URL = "account_login"

STATIC_URL = "/static/"

USE_TZ = True
USE_I18N = True
LANGUAGE_CODE = "en-us"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# A test-only German catalog for the publication email; the package itself
# ships English only.
LOCALE_PATHS = [BASE_DIR / "tests" / "locale"]
