"""Small HTTP client on top of urllib: records redirect chains, decodes gzip, caches, rate-limits."""

from __future__ import annotations

import gzip
import re
import socket
import ssl
import time
import urllib.error
import urllib.request
import zlib
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from urllib.parse import urljoin

REDIRECT_CODES = (301, 302, 303, 307, 308)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Make urllib raise on 3xx so we can follow redirects ourselves and record the chain."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D401
        return None


@dataclass
class Response:
    url: str
    final_url: str
    status: int = 0
    headers: Dict[str, str] = field(default_factory=dict)
    body: bytes = b""
    redirects: List[Tuple[int, str]] = field(default_factory=list)
    error: Optional[str] = None
    elapsed: float = 0.0       # total, including redirect hops
    final_elapsed: float = 0.0  # the final URL alone

    @property
    def ok(self) -> bool:
        return self.error is None and 200 <= self.status < 300

    def header(self, name: str, default: str = "") -> str:
        return self.headers.get(name.lower(), default)

    @property
    def content_type(self) -> str:
        return self.header("content-type").split(";")[0].strip().lower()

    @property
    def text(self) -> str:
        charset = None
        m = re.search(r"charset=([\w-]+)", self.header("content-type"), re.I)
        if m:
            charset = m.group(1)
        else:
            m = re.search(rb"<meta[^>]+charset=[\"']?([\w-]+)", self.body[:4096], re.I)
            if m:
                charset = m.group(1).decode("ascii", "ignore")
        for enc in (charset, "utf-8"):
            if not enc:
                continue
            try:
                return self.body.decode(enc)
            except (LookupError, UnicodeDecodeError):
                continue
        return self.body.decode("utf-8", "replace")


def _decode_body(body: bytes, encoding: str) -> bytes:
    encoding = (encoding or "").lower()
    try:
        if "gzip" in encoding or body[:2] == b"\x1f\x8b":
            return gzip.decompress(body)
        if "deflate" in encoding:
            try:
                return zlib.decompress(body)
            except zlib.error:
                return zlib.decompress(body, -zlib.MAX_WBITS)
    except (OSError, zlib.error, EOFError):
        return body
    return body


def _headers_to_dict(msg) -> Dict[str, str]:
    out: Dict[str, str] = {}
    if msg is None:
        return out
    for key in set(k.lower() for k in msg.keys()):
        values = msg.get_all(key) or []
        out[key] = ", ".join(values)
    return out


class Fetcher:
    def __init__(
        self,
        user_agent: str,
        timeout: float = 15.0,
        delay: float = 0.2,
        max_bytes: int = 5_000_000,
        max_redirects: int = 10,
    ) -> None:
        self.user_agent = user_agent
        self.timeout = timeout
        self.delay = delay
        self.max_bytes = max_bytes
        self.max_redirects = max_redirects
        self.cache: Dict[str, Response] = {}
        self.requests = 0
        self._last = 0.0
        self._opener = urllib.request.build_opener(_NoRedirect)

    def _wait(self) -> None:
        if self.delay <= 0:
            return
        gap = time.time() - self._last
        if gap < self.delay:
            time.sleep(self.delay - gap)

    def get(self, url: str) -> Response:
        if url in self.cache:
            return self.cache[url]
        resp = self._get(url)
        self.cache[url] = resp
        return resp

    def _get(self, url: str) -> Response:
        redirects: List[Tuple[int, str]] = []
        current = url
        spent = 0.0  # time on the wire, excluding our own politeness delay
        for _ in range(self.max_redirects + 1):
            self._wait()
            self._last = start = time.time()
            self.requests += 1
            req = urllib.request.Request(
                current,
                headers={
                    "User-Agent": self.user_agent,
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,text/plain;q=0.8,*/*;q=0.5",
                    "Accept-Encoding": "gzip, deflate",
                    "Accept-Language": "en;q=0.9,*;q=0.5",
                },
            )
            try:
                raw = self._opener.open(req, timeout=self.timeout)
                status = raw.status
                headers = _headers_to_dict(raw.headers)
                body = raw.read(self.max_bytes)
                raw.close()
            except urllib.error.HTTPError as e:
                status = e.code
                headers = _headers_to_dict(e.headers)
                if status in REDIRECT_CODES and headers.get("location"):
                    redirects.append((status, current))
                    spent += time.time() - start
                    current = urljoin(current, headers["location"].split(",")[0].strip())
                    continue
                try:
                    body = e.read(self.max_bytes)
                except Exception:  # pragma: no cover - depends on server
                    body = b""
            except (urllib.error.URLError, socket.timeout, ssl.SSLError, ConnectionError, ValueError, OSError) as e:
                reason = getattr(e, "reason", e)
                return Response(url=url, final_url=current, redirects=redirects,
                                error=str(reason) or e.__class__.__name__, elapsed=spent + time.time() - start)
            hop = time.time() - start
            spent += hop
            body = _decode_body(body, headers.get("content-encoding", ""))
            return Response(url=url, final_url=current, status=status, headers=headers, body=body,
                            redirects=redirects, elapsed=spent, final_elapsed=hop)
        return Response(url=url, final_url=current, redirects=redirects,
                        error="too many redirects", elapsed=spent)
