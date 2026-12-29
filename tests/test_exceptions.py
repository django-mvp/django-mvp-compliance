"""Tests for mvp_compliance.exceptions."""

import inspect

import pytest
from django.core.exceptions import ValidationError

from mvp_compliance import exceptions

EXCEPTIONS = [
    pytest.param(cls, id=name)
    for name, cls in inspect.getmembers(exceptions, inspect.isclass)
    if cls.__module__ == exceptions.__name__
]


class TestExceptions:
    @pytest.mark.parametrize("exception", EXCEPTIONS)
    def test_none_is_a_validation_error(self, exception):
        # ADR 0003: a validation error is caught by form code and shown beside a
        # field, which would swallow a refusal to rewrite a legal record.
        assert not issubclass(exception, ValidationError)

    def test_every_exception_of_the_module_is_covered(self):
        assert len(EXCEPTIONS) == 9
