"""Acumatica Authentication."""

from __future__ import annotations

import time

from hotglue_singer_sdk.authenticators import OAuthAuthenticator, SingletonMeta
from typing_extensions import override


class AcumaticaAuthenticator(OAuthAuthenticator, metaclass=SingletonMeta):
    """Authenticator class for Acumatica."""

    @override
    @property
    def oauth_request_body(self) -> dict:
        """Define the OAuth request body for the Acumatica API.

        Returns:
            A dict with the request body
        """
        return {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "refresh_token": self._tap.config["refresh_token"],
            "grant_type": "refresh_token",
        }

    @override
    def is_token_valid(self) -> bool:
        """Reuse the stored access token while it has more than two minutes left.

        The SDK treats every token as stale until this process refreshes it. Acumatica
        refresh tokens are single-use, so that refresh rotates the token on every run and
        invalidates any other copy of it.
        """
        if self.last_refreshed is None:
            token = self.access_token or self._tap.config.get("access_token")
            expires_at = self.expires_in or self._tap.config.get("expires_in")
            if token and expires_at and int(expires_at) - int(time.time()) > 120:
                self.access_token = token
                self.expires_in = int(expires_at)
                return True
        return super().is_token_valid()
