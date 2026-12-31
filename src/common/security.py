"""Shared input checks and strict JSON encoding."""

import hashlib
import json
import os
import re
import stat
from pathlib import Path
from typing import Any


class AcquisitionError(Exception):
    """Safe to log. Never include raw network, filesystem or configuration input."""


def require(condition: object, reason: str) -> None:
    if not condition:
        raise AcquisitionError(reason)


def identifier(value: object) -> str:
    require(isinstance(value, str) and re.fullmatch("[0-9a-f]{8}", value), "Invalid ID")
    return str(value)


def text(value: object) -> str:
    require(isinstance(value, str) and value.strip(), "Expected nonempty text")
    return str(value)


def number(value: object, minimum: int = 0) -> int:
    require(type(value) is int and value >= minimum, "Invalid count")
    return int(value)


def sequence(value: Any) -> list:
    require(isinstance(value, list) and value, "Expected nonempty list")
    return value


def unique_fields(pairs: list[tuple[str, Any]], *, reason: str = "Duplicate JSON key") -> dict:
    result = dict(pairs)
    require(len(pairs) == len(result), reason)
    return result


def invalid_constant(_: str) -> None:
    raise AcquisitionError("Invalid JSON number")


MIB = 1024**2


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def encode(item: object) -> bytes:
    return (json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def parse(raw: bytes | str) -> dict:
    value = json.loads(raw, object_pairs_hook=unique_fields, parse_constant=invalid_constant)
    require(isinstance(value, dict), "Unexpected response structure")
    return value


def _check_folder(folder: Path, device: int) -> None:
    info = folder.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_dev == device
            and info.st_uid == os.getuid() and not info.st_mode & 0o077,
            "Unsafe Bronze destination directory")
