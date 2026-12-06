"""Tests for the structured project error type."""

from schemaguard.errors import SGError


def test_sg_error_fields():
    error = SGError("E_TEST", "something failed", {"key": "value"}, recoverable=True)
    assert error.code == "E_TEST"
    assert error.message == "something failed"
    assert error.details == {"key": "value"}
    assert error.recoverable is True
    assert str(error) == "something failed"
    assert "E_TEST" in repr(error)
