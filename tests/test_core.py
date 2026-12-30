"""Tests standard tap features using the built-in SDK tests library."""

import datetime
import time
from unittest import mock

import pytest
from hotglue_singer_sdk.testing import get_standard_tap_tests

from tap_acumatica.tap import TapAcumatica

SAMPLE_CONFIG = {
    "start_date": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d"),
    # TODO: Initialize minimal tap config
    "api_url": "http://acumatica.example",
    "client_id": "placeholder",
    "client_secret": "placeholder",
}

# _test_stream_connections makes live HTTP calls; excluded by default.
# Replace SAMPLE_CONFIG placeholders with real credentials and call it directly.
_STANDARD_TESTS = [
    t
    for t in get_standard_tap_tests(TapAcumatica, config=SAMPLE_CONFIG)
    if getattr(t, "__name__", "") != "_test_stream_connections"
]


@pytest.mark.parametrize("test_func", _STANDARD_TESTS)
def test_standard(test_func):
    """Run built-in SDK tap tests (CLI output and catalog discovery)."""
    test_func()


# TODO: Create additional tests as appropriate for your tap.


@pytest.mark.parametrize(("seconds_left", "refreshes"), [(3600, False), (60, True)])
def test_stored_access_token_is_reused_until_near_expiry(seconds_left, refreshes):
    """A fresh run must not rotate the single-use refresh token while the token is valid."""
    config = {
        **SAMPLE_CONFIG,
        "refresh_token": "refresh",
        "access_token": "stored",
        "expires_in": int(time.time()) + seconds_left,
    }
    stream = TapAcumatica(config=config).discover_streams()[0]
    authenticator_cls = type(stream.authenticator)
    authenticator_cls._SingletonMeta__single_instance = None  # each case needs a new instance
    with mock.patch.object(authenticator_cls, "update_access_token") as refresh:
        authenticator = stream.authenticator
        headers = authenticator.auth_headers
    assert refresh.called is refreshes
    if not refreshes:
        assert headers["Authorization"] == "Bearer stored"


def test_configured_endpoint_version_skips_lookup():
    """A pinned endpoint version is used without asking the instance."""
    config = {**SAMPLE_CONFIG, "endpoint_version": "24.200.001"}
    with mock.patch("tap_acumatica.client.requests.get") as get:
        stream = TapAcumatica(config=config).discover_streams()[0]
        assert stream.url_base == "http://acumatica.example/entity/Default/24.200.001"
    get.assert_not_called()
