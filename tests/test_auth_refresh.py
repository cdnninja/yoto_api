"""Refresh-token grant responses that do not rotate the refresh token."""

import unittest
from unittest.mock import AsyncMock, MagicMock

from yoto_api.auth import Auth
from yoto_api.exceptions import YotoAPIError
from yoto_api.Token import Token


def _session_returning(body: dict) -> MagicMock:
    response = MagicMock()
    response.json = AsyncMock(return_value=body)
    ctx = MagicMock()
    ctx.__aenter__ = AsyncMock(return_value=response)
    ctx.__aexit__ = AsyncMock(return_value=False)
    session = MagicMock()
    session.post = MagicMock(return_value=ctx)
    return session


def _token() -> Token:
    return Token(
        access_token="old-access",
        refresh_token="old-refresh",
        token_type="Bearer",
        scope="family:library:view offline_access",
    )


class RefreshWithoutRotationTests(unittest.IsolatedAsyncioTestCase):
    async def test_refresh_keeps_existing_refresh_token_when_omitted(self) -> None:
        # Public clients without refresh-token rotation get a new access token
        # and no refresh_token (RFC 6749 section 6 allows this).
        session = _session_returning(
            {"access_token": "new-access", "expires_in": 3600, "token_type": "Bearer"}
        )
        new = await Auth(session, client_id="cid").refresh(_token())
        self.assertEqual(new.access_token, "new-access")
        self.assertEqual(new.refresh_token, "old-refresh")
        self.assertEqual(new.scope, "family:library:view offline_access")

    async def test_refresh_uses_rotated_refresh_token(self) -> None:
        session = _session_returning(
            {
                "access_token": "new-access",
                "refresh_token": "new-refresh",
                "expires_in": 3600,
            }
        )
        new = await Auth(session, client_id="cid").refresh(_token())
        self.assertEqual(new.refresh_token, "new-refresh")

    async def test_refresh_without_access_token_is_still_malformed(self) -> None:
        session = _session_returning({"expires_in": 3600})
        with self.assertRaises(YotoAPIError):
            await Auth(session, client_id="cid").refresh(_token())


if __name__ == "__main__":
    unittest.main()
