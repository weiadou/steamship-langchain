"""Utilities for generating and validating encrypted/signed download URLs.

This module intentionally avoids external crypto dependencies and relies on the
Python standard library (hmac / hashlib / base64 / time). It provides a simple
HMAC-SHA256 based URL signer that can be used to generate time-bound download
links. The resulting signature is appended as query parameters.

Example
-------
>>> signer = HmacURLSigner(secret="my-secret", expires_in_seconds=3600)
>>> url = "https://example.com/files/video.mp4"
>>> signed = signer.sign_url(url)
>>> signer.verify_url(signed)  # True before expiration
True
"""

from __future__ import annotations

import base64
import hmac
import time
from dataclasses import dataclass
from hashlib import sha256
from typing import Optional
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse


@dataclass
class HmacURLSigner:
    """Generate and verify HMAC-SHA256 signed URLs for downloads.

    Parameters
    ----------
    secret: str
        Secret used for HMAC. Keep this safe.
    expires_in_seconds: int
        Number of seconds from now until the signed URL expires.
    param_name: str
        Query parameter name for the signature.
    expires_param: str
        Query parameter name for the expiration timestamp (epoch seconds).
    include_path_only: bool
        If True, only the URL path and query are included in the signature base string
        (useful when your CDN terminates TLS or changes host). If False, the entire
        absolute URL (scheme+host+path+query) is used to compute the signature.
    """

    secret: str
    expires_in_seconds: int = 3600
    param_name: str = "token"
    expires_param: str = "expires"
    include_path_only: bool = False

    def _signature_base(self, url: str, expires: int) -> bytes:
        parsed = urlparse(url)
        if self.include_path_only:
            base = parsed.path
            if parsed.query:
                base += f"?{parsed.query}"
        else:
            base = urlunparse(parsed._replace(fragment=""))
        return f"{base}\n{expires}".encode("utf-8")

    def _sign(self, msg: bytes) -> str:
        digest = hmac.new(self.secret.encode("utf-8"), msg, sha256).digest()
        # URL-safe base64 without padding keeps links short
        return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")

    def sign_url(self, url: str, *, now: Optional[int] = None) -> str:
        """Return URL with appended signature and expiration parameters."""
        if now is None:
            now = int(time.time())
        expires = now + self.expires_in_seconds

        # Preserve existing query parameters
        parsed = urlparse(url)
        query = dict(parse_qsl(parsed.query, keep_blank_values=True))

        base = self._signature_base(url, expires)
        sig = self._sign(base)

        query[self.param_name] = sig
        query[self.expires_param] = str(expires)

        new_query = urlencode(query)
        return urlunparse(parsed._replace(query=new_query))

    def verify_url(self, url: str, *, now: Optional[int] = None) -> bool:
        """Verify the signature and expiration embedded in the URL.

        Returns False if either is missing or invalid.
        """
        if now is None:
            now = int(time.time())

        parsed = urlparse(url)
        query = dict(parse_qsl(parsed.query, keep_blank_values=True))

        token = query.get(self.param_name)
        expires_str = query.get(self.expires_param)
        if not token or not expires_str:
            return False
        try:
            expires = int(expires_str)
        except ValueError:
            return False

        if expires < now:
            return False

        # Recompute signature against URL with the same query (including other params)
        # We must exclude the signature itself from the signature base.
        filtered_query = {
            k: v for k, v in query.items() if k not in {self.param_name, self.expires_param}
        }
        rebuilt = urlunparse(parsed._replace(query=urlencode(filtered_query)))
        expected = self._sign(self._signature_base(rebuilt, expires))
        return hmac.compare_digest(expected, token)
