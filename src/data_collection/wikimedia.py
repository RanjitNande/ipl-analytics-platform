"""Serial public Wikimedia requests and replay of private, immutable evidence."""

import hashlib
import http.client
import io
import json
import os
import re
import stat
import time
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import unquote, urlsplit

from .bronze import _check_folder
from .download import TRANSIENT, USER_AGENT, _deadline, _retry_after, _stream, _Retry
from .history import _publish
from .inventory import require, unique_fields, invalid_constant
from .sources import AcquisitionError
from .storage import GIB, available_memory, check_disk, preflight

MIB = 1024**2
CACHE = Path("data/downloads/players")
PHOTOS = Path("data/bronze/images/players")
THUMBS = Path("data/silver/images/players")
MANIFESTS = Path("data/bronze/manifests/players")
REPORTS = Path("data/reports/players")
HOSTS = {"query.wikidata.org": "/sparql", "commons.wikimedia.org": "/w/api.php",
         "en.wikipedia.org": "/w/api.php"}


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def encode(item: object) -> bytes:
    return (json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def parse(raw: bytes | str) -> dict:
    value = json.loads(raw, object_pairs_hook=unique_fields, parse_constant=invalid_constant)
    require(isinstance(value, dict), "Unexpected response structure")
    return value


def read(root: Path, path: Path, limit: int) -> bytes | None:
    require(not path.is_absolute() and ".." not in path.parts and path.parts[0] == "data",
            "Unsafe player path")
    device = root.stat().st_dev
    for part in reversed(path.parents):
        if part != Path("."):
            if not os.path.lexists(root / part):
                return None
            _check_folder(root / part, device)
    path = root / path
    if not os.path.lexists(path):
        return None
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_dev == device
            and info.st_nlink == 1 and stat.S_IMODE(info.st_mode) == 0o400
            and 0 < info.st_size <= limit, "Unsafe player file")
    return path.read_bytes()


def save(root: Path, path: Path, raw: bytes, verify: bool = False) -> None:
    require(not path.is_absolute() and ".." not in path.parts and path.parts[0] == "data",
            "Invalid output path")
    _check_folder(root / "data", root.stat().st_dev)
    _publish(root / path, raw, sha(raw), root / "data", verify)


def endpoint(url: str, image: bool) -> tuple[str, str]:
    require(url.isascii() and len(url) <= 7500 and not re.search(r"[\s\\#\x00-\x1f]", url),
            "Unsafe Wikimedia URL")
    parts = urlsplit(url)
    host = parts.netloc
    require(parts.scheme == "https", "HTTPS required")
    if image:
        require(host in ("upload.wikimedia.org", "thumb.wikimedia.org") and not parts.query
                and (host == "upload.wikimedia.org" or parts.path.startswith("/wikipedia/commons/thumb/"))
                and re.fullmatch(r"/wikipedia/commons/(?:thumb/)?[0-9a-f]/[0-9a-f]{2}/[^/]+(?:/[^/]+)?",
                                 parts.path), "Unexpected media origin")
        decoded = unquote(parts.path, errors="strict")
        require(decoded.isprintable() and "\\" not in decoded and ".." not in decoded.split("/")
                and decoded.count("/") == parts.path.count("/"), "Invalid upload path")
    else:
        require(host in HOSTS and parts.path == HOSTS[host] and parts.query, "Unexpected API origin")
    return host, parts.path + ("?" + parts.query if parts.query else "")


class Busy(AcquisitionError):
    """The Commons search service asked clients to try again later."""


class Client:
    """One worker. No redirects, cookies, credentials, proxies or compressed transfer."""

    cache = CACHE

    def __init__(self, root: Path, online: bool):
        self.root = root
        self.online = online
        self.next_request = 0.0
        self.requests = 0
        self.hits = 0
        self.remaining = preflight(root, 64 * MIB)
        self.device = root.stat().st_dev
        _check_folder(root / "data", self.device)

    def request(self, url: str, image: bool = False) -> tuple[bytes, dict]:
        host, target = endpoint(url, image)
        require(self.online, "Offline cache miss")
        limit = 2 * MIB if image else 4 * MIB
        allowed = {"image/jpeg", "image/png"} if image else {
            "application/json", "application/sparql-results+json"}
        for attempt in range(1, 4):
            if self.requests % 50 == 0:
                self.remaining = preflight(self.root, 64 * MIB)
            require(self.remaining >= limit * 3 and available_memory() >= 2 * GIB + GIB // 2,
                    "Player resource reserve")
            check_disk(self.root, limit * 3)
            time.sleep(max(0, self.next_request - time.monotonic()))
            self.next_request = time.monotonic() + 1.1
            self.requests += 1
            connection = http.client.HTTPSConnection(host, timeout=25)
            try:
                with _deadline(45) as end:
                    connection.request("GET", target, headers={
                        "User-Agent": USER_AGENT.replace("3A.2", "3D"),
                        "Accept-Encoding": "identity", "Connection": "close"})
                    with connection.getresponse() as response:
                        if response.status in TRANSIENT:
                            delay = _retry_after(response.getheader("Retry-After"))
                            self.next_request = max(self.next_request, time.monotonic() + delay)
                            raise _Retry("Server busy")
                        if image and response.status in (404, 410):
                            raise FileNotFoundError("Unavailable photo")
                        require(response.status == 200, f"Wikimedia HTTP {response.status}")
                        mime = response.headers.get_content_type()
                        require(mime in allowed and len(response.headers.get_all("Content-Type", [])) == 1,
                                "Unexpected Wikimedia MIME type")
                        source = SimpleNamespace(content_type=mime, max_bytes=limit, expected_sha256=None)
                        receipt = dict(url=url, content_type=mime, attempts=attempt, retrieved=now())
                        stream = io.BytesIO()
                        _stream(response, source, self.root, stream, receipt, end)
                        self.remaining -= receipt["file_size"] * 3
                        return stream.getvalue(), receipt
            except (_Retry, TimeoutError, ConnectionError, http.client.IncompleteRead):
                self.next_request = max(self.next_request, time.monotonic() + 2**attempt)
                if attempt == 3:
                    raise _Retry("Retries exhausted") from None
            finally:
                connection.close()

    def metadata(self, url: str, name: str, *, paginate: bool = False) -> tuple[dict, dict]:
        endpoint(url, False)
        require(re.fullmatch("[a-z0-9_]+", name), "Unsafe cache key")
        path = self.cache / (name + "_" + sha(url.encode())[:12] + ".json")
        raw = read(self.root, path, 12 * MIB)
        if raw is None:
            body, receipt = self.request(url)
            doc = parse(body)
            if doc.get("error", {}).get("code") == "cirrussearch-too-busy-error":
                raise Busy("Commons search busy")
            require("error" not in doc and "errors" not in doc and (paginate or "continue" not in doc),
                    "Incomplete Wikimedia response")
            save(self.root, path, encode(dict(receipt=receipt, body=body.decode("utf-8"))))
        else:
            cached = parse(raw)
            receipt, body = cached["receipt"], cached["body"].encode()
            require(receipt["url"] == url and sha(body) == receipt["sha256"]
                    and len(body) == receipt["file_size"], "Changed player cache")
            doc = parse(body)
            require("error" not in doc and "errors" not in doc and (paginate or "continue" not in doc),
                    "Incomplete cached response")
            self.hits += 1
        return doc, dict(path=str(path), sha256=receipt["sha256"], retrieved=receipt["retrieved"])
