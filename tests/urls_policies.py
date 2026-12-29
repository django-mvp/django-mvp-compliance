"""A project that mounts the package's pages under a prefix of its own."""

from django.urls import include, path

urlpatterns = [
    path("", include("mvp.urls")),
    path("accounts/", include("allauth.urls")),
    path("policies/", include("mvp_compliance.urls")),
]
