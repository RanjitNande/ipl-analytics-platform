"""Load a reviewed catalogue. Callers select IDs, never arbitrary network URLs."""

import json
import re
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CATALOGUE = ROOT / "configs/sources.json"
# Only reviewed providers and data formats belong here. The catalogue narrows
# these rules to exact URLs, including an optional per-source redirect list.
ENDPOINTS = {
    ("cricsheet", "application/zip"): r"https://cricsheet\.org/downloads/[a-z0-9_]+_json\.zip",
    ("cricsheet", "text/csv"): r"https://cricsheet\.org/register/[a-z0-9_]+\.csv",
}


class AcquisitionError(Exception):
    """Safe to log. Never include raw network, filesystem or configuration input."""


@dataclass(frozen=True)
class Source:
    source_id: str
    provider: str
    dataset_name: str
    source_url: str
    content_type: str
    max_bytes: int
    license_id: str
    license_url: str
    attribution: str
    competition_id: str | None = None
    source_revision: str | None = None
    entity_id: str | None = None
    expected_sha256: str | None = None
    redirects: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        rule = ENDPOINTS.get((self.provider, self.content_type))
        if not rule or not all(
            re.fullmatch(rule, url) for url in (self.source_url, *self.redirects)
        ):
            raise ValueError("Unapproved source or redirect URL")
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,79}", self.source_id):
            raise ValueError("Invalid source ID")
        if type(self.max_bytes) is not int or self.max_bytes <= 0:
            raise ValueError("Invalid byte limit")
        if self.expected_sha256 is not None and not re.fullmatch(
            r"[0-9a-f]{64}", self.expected_sha256
        ):
            raise ValueError("Invalid trusted SHA-256")
        if not all(s.strip() for s in (self.dataset_name, self.license_id, self.attribution)):
            raise ValueError("Missing source or rights information")
        if not re.fullmatch(r"https://[a-z0-9.-]+/[\w./-]+", self.license_url):
            raise ValueError("Invalid licence URL")


def load_sources(path: Path = CATALOGUE) -> dict[str, Source]:
    """Read trusted project configuration and reject ambiguous selections."""
    config = json.loads(path.read_text(encoding="utf-8"))
    entries = config.pop("sources")
    sources: dict[str, Source] = {}
    urls: set[str] = set()
    for entry in entries:
        redirects = tuple(entry.pop("redirects", []))
        source = Source(**config, **entry, redirects=redirects)
        if source.source_id in sources or source.source_url in urls:
            raise ValueError("Duplicate source ID or URL")
        sources[source.source_id] = source
        urls.add(source.source_url)
    if not sources:
        raise ValueError("Empty catalogue")
    return sources
