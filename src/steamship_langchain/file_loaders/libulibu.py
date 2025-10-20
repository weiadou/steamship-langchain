"""Import content from libulibu (or similar sites) and attach encrypted download links.

This loader fetches a given page URL, stores the raw HTML in a Steamship File, and optionally
extracts download links (<a href="...">) to attach signed URLs as tags using a simple HMAC-based
signer.

It avoids external dependencies by using the Python standard library for HTTP access and
HTML parsing. If you require custom extraction logic, you can subclass this loader.
"""
from __future__ import annotations

import logging
import re
from html.parser import HTMLParser
from typing import Any, Dict, Iterable, List, Optional
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from steamship import Block, File, MimeTypes, Steamship, Tag
from steamship.data import TagKind  # noqa: F401
from steamship.data.tags.tag_constants import ProvenanceTag  # noqa: F401

from steamship_langchain.file_loaders import BaseFileLoader
from steamship_langchain.file_loaders import add_tags_to_file_from_url as _add_tags
from steamship_langchain.tools.secure_download import HmacURLSigner


class _LinkExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links: List[str] = []

    def handle_starttag(self, tag: str, attrs: List[tuple]):
        if tag.lower() == "a":
            for k, v in attrs:
                if k.lower() == "href" and v:
                    self.links.append(v)


class LibulibuFileLoader(BaseFileLoader):
    """Load a web page and attach encrypted download links via tags.

    Parameters
    ----------
    client: Steamship
        Steamship client for the target workspace.
    signer: Optional[HmacURLSigner]
        If provided, each discovered download link is signed and attached as a tag.
    allowed_extensions: Optional[Iterable[str]]
        If set, only links ending with these extensions (case-insensitive) are considered downloads.
        Examples: {".zip", ".rar", ".7z", ".mp4", ".mp3", ".pdf"}
    user_agent: Optional[str]
        Custom User-Agent to send when fetching the page.
    """

    signer: Optional[HmacURLSigner] = None
    allowed_extensions: Optional[Iterable[str]] = None
    user_agent: Optional[str] = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36"
    )

    def _fetch(self, url: str) -> str:
        headers = {"User-Agent": self.user_agent} if self.user_agent else {}
        req = Request(url, headers=headers)
        with urlopen(req, timeout=20) as resp:
            # Try to decode with charset from headers, fallback to utf-8
            charset = resp.headers.get_content_charset() or "utf-8"
            data = resp.read()
            try:
                return data.decode(charset, errors="replace")
            except Exception:  # pragma: no cover - ultra defensive
                return data.decode("utf-8", errors="replace")

    def _extract_links(self, base_url: str, html: str) -> List[str]:
        parser = _LinkExtractor()
        parser.feed(html)
        raw_links = parser.links
        absolute = []
        for href in raw_links:
            # Skip anchors and JS handlers
            if not href or href.startswith("#") or href.lower().startswith("javascript:"):
                continue
            absolute.append(urljoin(base_url, href))
        return absolute

    def _is_download(self, url: str) -> bool:
        if self.allowed_extensions is None:
            return True
        path = urlparse(url).path.lower()
        return any(path.endswith(ext.lower()) for ext in self.allowed_extensions)

    def _attach_signed_links(self, file: File, page_url: str, links: List[str]):
        if self.signer is None:
            return
        try:
            for link in links:
                if not self._is_download(link):
                    continue
                signed = self.signer.sign_url(link)
                Tag.create(
                    client=self.client,
                    file_id=file.id,
                    kind="encrypted-download",
                    name="encrypted-download",
                    value={
                        "source_url": link,
                        "signed_url": signed,
                        "signer": "hmac-sha256",
                    },
                )
        except Exception as e:  # pragma: no cover - robust to tagging errors
            logging.warning(f"Failed to attach signed links: {e}")

    def load(self, path: str, metadata: Optional[Dict[str, Any]] = None) -> List[File]:  # type: ignore[override]
        # `path` is a web URL for this loader
        html = self._fetch(path)

        # Optionally strip script/style to keep it small (basic heuristic)
        cleaner = re.sub(r"<script[\s\S]*?</script>", "", html, flags=re.IGNORECASE)
        cleaner = re.sub(r"<style[\s\S]*?</style>", "", cleaner, flags=re.IGNORECASE)

        web_file = File.create(
            client=self.client,
            mime_type=MimeTypes.HTML,
            blocks=[Block(text=cleaner)],
        )

        # Also attach timestamp + metadata using built-in helper for consistency
        _add_tags(client=self.client, url=path, file=web_file, metadata=metadata)

        links = self._extract_links(path, html)
        self._attach_signed_links(web_file, path, links)
        web_file.refresh()
        return [web_file]
