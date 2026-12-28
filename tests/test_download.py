"""Synthetic HTTP traffic only. Exercise the standard library response parser."""

import hashlib
import http.client
import io
import json
import logging
import ssl
import subprocess
import sys
import zipfile
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from data_collection import download, storage
from data_collection.download import Downloader, Policy
from data_collection.sources import CATALOGUE, ROOT, AcquisitionError, load_sources

KEY = "cricsheet-people"
BODY = b"synthetic\n1\n"
SHA = hashlib.sha256(BODY).hexdigest()


def response(body: bytes = BODY, status: int = 200, mime: str = "text/csv; charset=utf-8",
             headers: str = "", length: str | None = None) -> bytes:
    size = str(len(body)) if length is None else length
    framing = f"Content-Length: {size}\r\n" if size else ""
    return (f"HTTP/1.1 {status} Synthetic\r\nContent-Type: {mime}\r\n"
            f"{framing}{headers}\r\n").encode() + body


class Network:
    def __init__(self) -> None:
        self.queue: list[bytes | BaseException] = []
        self.requests: list[str] = []
        self.waits: list[float] = []
        self.time = 0.0

    def sleep(self, delay: float) -> None:
        self.waits.append(delay)
        self.time += delay

    def connection(self, host: str, *, timeout: float, context: ssl.SSLContext) -> SimpleNamespace:
        assert host == "cricsheet.org"
        assert context.check_hostname and context.verify_mode == ssl.CERT_REQUIRED
        assert timeout == 4
        data = self.queue.pop(0)

        def connect() -> None:
            if isinstance(data, BaseException):
                raise data

        def settimeout(value: float) -> None:
            assert value == 7

        def request(method: str, path: str, headers: dict[str, str]) -> None:
            assert method == "GET" and headers["User-Agent"].startswith("CricIntel/")
            assert headers["Accept-Encoding"] == "identity"
            self.requests.append(path)

        def getresponse() -> http.client.HTTPResponse:
            sock = SimpleNamespace(makefile=lambda mode: io.BytesIO(data))
            result = http.client.HTTPResponse(sock)
            result.begin()
            return result

        return SimpleNamespace(connect=connect, request=request, getresponse=getresponse,
                               sock=SimpleNamespace(settimeout=settimeout), close=lambda: None)


@pytest.fixture
def net(monkeypatch: pytest.MonkeyPatch) -> Network:
    network = Network()
    monkeypatch.setattr(storage, "RESERVE", 0)
    monkeypatch.setattr(storage, "available_memory", lambda: 3 * storage.GIB)
    monkeypatch.setattr(http.client, "HTTPSConnection", network.connection)
    clock = SimpleNamespace(monotonic=lambda: network.time, sleep=network.sleep, time=lambda: 0)
    monkeypatch.setattr(download, "time", clock)
    return network


@pytest.fixture
def worker(tmp_path: Path, net: Network) -> Downloader:
    return Downloader(workspace=tmp_path, policy=Policy(4, 7, retries=2))


def records(workspace: Path) -> list[dict]:
    return [json.loads(p.read_bytes()) for p in workspace.glob("data/downloads/manifests/*.json")]


def test_catalogue_and_offline_plan(tmp_path: Path) -> None:
    sources = load_sources()
    assert len(sources) == 9
    assert all(s.expected_sha256 is None and not s.redirects for s in sources.values())
    cmd = [sys.executable, "-I", str(ROOT / "scripts/plan_acquisition.py")]
    result = subprocess.run(cmd, cwd=tmp_path, capture_output=True, check=True)
    plan = [json.loads(line) for line in result.stdout.splitlines()]
    assert {p["source_id"] for p in plan if p["mode"] == "dry-run"} == sources.keys()
    assert not list(tmp_path.iterdir())
    assert subprocess.run(cmd + ["--source", "unknown"], capture_output=True).returncode == 2


@pytest.mark.parametrize("url", [
    "http://cricsheet.org/register/names.csv", "https://cricsheet.org.example/register/names.csv",
    "https://user@cricsheet.org/register/names.csv", "https://cricsheet.org:444/register/names.csv",
    "https://cricsheet.org/register/../other.csv", "https://cricsheet.org/register/%2e.csv",
    "https://cricsheet.org/register/names.csv?token=private", "file:///tmp/other.csv",
])
def test_invalid_url(url: str) -> None:
    with pytest.raises(ValueError, match="Unapproved"):
        replace(load_sources()[KEY], source_url=url)


def test_reject_duplicate_config(tmp_path: Path) -> None:
    config = json.loads(CATALOGUE.read_bytes())
    config["sources"].append(config["sources"][0])
    path = tmp_path / "config"
    path.write_text(json.dumps(config))
    with pytest.raises(ValueError, match="Duplicate"):
        load_sources(path)


def test_repeat_restart_refresh_and_overlap(worker: Downloader, net: Network) -> None:
    net.queue.extend([response(headers='ETag: "v1"\r\nLast-Modified: Tue, 01 Jan 2019 00:00:00 GMT\r\n'),
                      response(), response(), response(b"synthetic\n2\n")])
    first = worker.acquire(KEY)
    root = worker.workspace
    raw = root / first["local_path"]
    assert raw.read_bytes() == BODY and raw.stat().st_mode & 0o077 == 0
    assert first["sha256"] == SHA and first["file_size"] == len(BODY)
    assert first["status"] == "success" and first["error"] is None
    assert first["etag"] == '"v1"' and first["last_modified"].endswith("GMT")
    assert first["source_revision"] is None and not first["checksum_verified"]
    assert first["acquired_at_utc"].endswith("+00:00") and first["http_status"] == 200
    assert first["license_id"] == "ODC-By-1.0" and first["attribution"]
    assert first["final_url"] == first["source_url"]
    assert worker.acquire(KEY) == Downloader(workspace=root).acquire(KEY) == first
    assert records(root) == [first] and len(net.requests) == 1
    assert worker.acquire(KEY, refresh=True)["local_path"] == first["local_path"]
    assert worker.acquire("cricsheet-names")["local_path"] == first["local_path"]
    assert len(list(raw.parent.iterdir())) == 1
    assert worker.acquire(KEY, refresh=True)["sha256"] != SHA
    assert len(records(root)) == 4 and len(list(raw.parent.iterdir())) == 2
    assert raw.read_bytes() == BODY and net.waits == [1, 1, 1]


@pytest.mark.parametrize("location", [
    "https://other.example/?token=private", "/register/names.csv", "//other.example/path"
])
def test_redirect_denied(worker: Downloader, net: Network, location: str,
                         caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    net.queue.append(response(status=302, headers=f"Location: {location}\r\n"))
    with pytest.raises(AcquisitionError, match="redirect"):
        worker.acquire(KEY)
    assert len(net.requests) == 1
    assert location not in caplog.text and location not in json.dumps(records(worker.workspace))
    assert json.loads(caplog.records[-1].message)["event"] == "failed"


def test_explicit_redirect_and_verified_digest(worker: Downloader, net: Network) -> None:
    target = worker.sources["cricsheet-names"].source_url
    worker.sources[KEY] = replace(worker.sources[KEY], redirects=(target,), expected_sha256=SHA)
    net.queue.extend([response(status=301, headers=f"Location: {target}\r\n"), response()])
    result = worker.acquire(KEY)
    assert result["checksum_verified"] and result["final_url"] == target
    assert len(net.requests) == 2 and net.waits == [1]


def test_backoff_and_retry_after(worker: Downloader, net: Network) -> None:
    net.queue.extend([TimeoutError("private"), response(status=503), response()])
    assert worker.acquire(KEY)["attempts"] == 3
    assert net.waits == [2, 4]
    net.queue.extend([response(status=429, headers="Retry-After: 12\r\n"), response()])
    assert worker.acquire(KEY, refresh=True)["attempts"] == 2
    assert net.waits[-1] == 12


@pytest.mark.parametrize(("data", "message", "tries"), [
    (response(status=403), "HTTP 403", 1),
    (response(status=206), "HTTP 206", 1),
    (response(status=429, headers="Retry-After: 5000\r\n"), "Retry-After", 1),
    (response(status=502), "HTTP 502", 3),
    (TimeoutError("private"), "TimeoutError", 3),
    (ssl.SSLCertVerificationError("private"), "SSLCertVerificationError", 1),
    (response(length="200"), "Interrupted", 3),
    (response(length="", headers="Transfer-Encoding: chunked\r\n", body=b"5\r\nx"), "IncompleteRead", 3),
    (response(length="9000000"), "Declared size", 1),
    (response(length="-2"), "Content-Length", 1),
    (response(length=""), "end of transfer", 1),
    (response(headers="Content-Encoding: gzip\r\n"), "encoding", 1),
    (response(mime="text/html"), "content type", 1),
    (response(b""), "Empty", 1),
])
def test_failure_manifest_and_cleanup(worker: Downloader, net: Network, data: bytes | Exception,
                                      message: str, tries: int) -> None:
    net.queue.extend([data] * tries)
    with pytest.raises(AcquisitionError, match=message):
        worker.acquire(KEY)
    assert not net.queue
    record, = records(worker.workspace)
    assert record["attempts"] == tries and record["status"] == "failed"
    assert "private" not in str(record)
    assert record["local_path"] is None and message in record["error"]
    assert not list((worker.workspace / "data/downloads/objects").iterdir())


def test_interrupted_and_resumed_from_zero(worker: Downloader, net: Network) -> None:
    net.queue.extend([response(b"partial", length="100"), response()])
    assert worker.acquire(KEY)["sha256"] == SHA
    assert not list(worker.workspace.rglob("*.part"))


def test_chunked_body_and_inconsistent_manifest(worker: Downloader, net: Network) -> None:
    framed = b"c\r\n" + BODY + b"\r\n0\r\n\r\n"
    net.queue.append(response(framed, length="", headers="Transfer-Encoding: chunked\r\n"))
    record = worker.acquire(KEY)
    assert record["sha256"] == SHA
    path, = worker.workspace.glob("data/downloads/manifests/*.json")
    path.write_text(json.dumps({**record, "acquisition_id": "invalid"}))
    with pytest.raises(AcquisitionError, match="manifest identity"):
        worker.acquire(KEY)
    assert len(net.requests) == 1


def test_cancel_cleanup(worker: Downloader, net: Network) -> None:
    net.queue.append(KeyboardInterrupt())
    with pytest.raises(KeyboardInterrupt):
        worker.acquire(KEY)
    assert not list(worker.workspace.rglob("*.part"))


def test_stream_limit_and_checksum(worker: Downloader, net: Network) -> None:
    original = worker.sources[KEY]
    worker.sources[KEY] = replace(original, max_bytes=storage.CHUNK)
    net.queue.append(response(b"x" * (storage.CHUNK + 1), length=""))
    with pytest.raises(AcquisitionError, match="Stream exceeds"):
        worker.acquire(KEY)
    worker.sources[KEY] = replace(original, expected_sha256="0" * 64)
    net.queue.append(response())
    with pytest.raises(AcquisitionError, match="mismatch"):
        worker.acquire(KEY)
    assert not list((worker.workspace / "data/downloads/objects").iterdir())


@pytest.mark.parametrize("resource", ["disk", "memory", "budget"])
def test_reserves_before_network(worker: Downloader, net: Network, resource: str,
                                 monkeypatch: pytest.MonkeyPatch) -> None:
    if resource == "disk":
        monkeypatch.setattr(storage, "RESERVE", 10**18)
    elif resource == "memory":
        monkeypatch.setattr(storage, "available_memory", lambda: 2 * storage.GIB)
    else:
        monkeypatch.setattr(storage, "BUDGET", 1)
    with pytest.raises(AcquisitionError, match=resource):
        worker.acquire(KEY)
    assert not net.requests


def test_zip_before_publication(worker: Downloader, net: Network) -> None:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as archive:
        archive.writestr("test.json", b'{"nested":[null]}')
    net.queue.extend([response(buf.getvalue(), mime="application/zip"),
                      response(b"corrupt", mime="application/zip")])
    good = worker.acquire("cricsheet-wpl")
    assert good["competition_id"] == "wpl"
    with pytest.raises(AcquisitionError, match="ZIP"):
        worker.acquire("cricsheet-wpl", refresh=True)
    assert worker.acquire("cricsheet-wpl") == good
    assert not list(worker.workspace.rglob("*.part"))
    worker.limits = replace(worker.limits, member_bytes=1)
    with pytest.raises(AcquisitionError, match="expansion"):
        worker.acquire("cricsheet-wpl")


def test_tampered_cache_never_overwritten(worker: Downloader, net: Network) -> None:
    net.queue.extend([response(), response()])
    path = worker.workspace / worker.acquire(KEY)["local_path"]
    path.write_bytes(b"damaged")
    for refresh in (False, True):
        with pytest.raises(AcquisitionError, match="verification"):
            worker.acquire(KEY, refresh=refresh)
    assert path.read_bytes() == b"damaged"


def test_known_overlap_without_another_request(worker: Downloader, net: Network) -> None:
    net.queue.append(response())
    obj = worker.acquire(KEY)["local_path"]
    other = "cricsheet-names"
    worker.sources[other] = replace(worker.sources[other], expected_sha256=SHA)
    reused = worker.acquire(other)
    assert reused["status"] == "reused" and reused["local_path"] == obj
    assert reused["attempts"] == 0 and reused["http_status"] is reused["final_url"] is None
    assert worker.acquire(other) == reused and len(net.requests) == 1


def test_manifest_write_failure_and_restart(worker: Downloader, net: Network,
                                           monkeypatch: pytest.MonkeyPatch) -> None:
    def unavailable(*args: object) -> None:
        raise OSError("private")

    net.queue.extend([response(), response()])
    with monkeypatch.context() as context:
        context.setattr(download.manifest, "save", unavailable)
        with pytest.raises(AcquisitionError, match="manifest publication"):
            worker.acquire(KEY)
    assert not records(worker.workspace)
    assert worker.acquire(KEY)["status"] == "success"
    assert len(list((worker.workspace / "data/downloads/objects").iterdir())) == 1


def test_disk_pressure_during_transfer(worker: Downloader, net: Network,
                                       monkeypatch: pytest.MonkeyPatch) -> None:
    readings = iter([100, 100, 100, 0, 100])
    monkeypatch.setattr(storage.shutil, "disk_usage",
                        lambda path: SimpleNamespace(free=next(readings) * storage.GIB))
    net.queue.append(response(b"x" * (storage.CHUNK + 1)))
    with pytest.raises(AcquisitionError, match="disk"):
        worker.acquire(KEY)
    assert not list((worker.workspace / "data/downloads/objects").iterdir())
    assert records(worker.workspace)[0]["status"] == "failed"


@pytest.mark.parametrize("wire", [
    b"1\r\nx!!0\r\n\r\n", b"1\r\nx\r\n0\r\n", b"1\r\nx\r\n0\r\nX: y\r\n",
    b"+1\r\nx\r\n0\r\n\r\n", b"1\r\nx\r\n", b"1\r\nx\r\n0\r\n\n",
    b"Z\r\nx\r\n0\r\n\r\n",
], ids=["separator", "no-end", "trailer", "signed", "no-zero", "bare-lf", "invalid"])
def test_bad_chunks(worker: Downloader, net: Network, wire: bytes) -> None:
    worker.policy = replace(worker.policy, retries=0)
    net.queue.append(response(wire, length="", headers="Transfer-Encoding: chunked\r\n"))
    with pytest.raises(AcquisitionError):
        worker.acquire(KEY)
    assert not list((worker.workspace / "data/downloads/objects").iterdir())


@pytest.mark.parametrize("header", [
    "Content-Length: 12", "Content-Length: 13", "Transfer-Encoding: chunked",
    "Transfer-Encoding: gzip", "Content-Encoding: br",
])
def test_bad_framing(worker: Downloader, net: Network, header: str) -> None:
    net.queue.append(response(headers=header + "\r\n"))
    with pytest.raises(AcquisitionError):
        worker.acquire(KEY)


def test_failure_time(worker: Downloader, net: Network) -> None:
    net.queue.append(response(status=404))
    with pytest.raises(AcquisitionError):
        worker.acquire(KEY)
    failure, = records(worker.workspace)
    assert failure["acquired_at_utc"] is None
    assert failure["completed_at_utc"] >= failure["started_at_utc"]


@pytest.mark.parametrize(("key", "bad"), [
    ("acquired_at_utc", "invalid"), ("attempts", -1), ("file_size", float(len(BODY))),
    ("etag", 42), ("http_status", 200.0), ("checksum_verified", True),
    ("completed_at_utc", "2000-01-01T00:00:00.000000+00:00"),
    ("reused_at_utc", "2000-01-01T00:00:00.000000+00:00"),
    ("status", "reused"), ("status", "failed"), ("attempts", True),
])
def test_invalid_provenance(worker: Downloader, net: Network, key: str, bad: object) -> None:
    net.queue.append(response())
    record = worker.acquire(KEY)
    path, = worker.workspace.glob("data/downloads/manifests/*.json")
    path.write_text(json.dumps({**record, key: bad}))
    with pytest.raises(AcquisitionError):
        worker.acquire(KEY)


@pytest.mark.parametrize("stage", ["connect", "headers", "body", "redirect", "retry", "rate"])
def test_total_deadline(worker: Downloader, net: Network, stage: str,
                        monkeypatch: pytest.MonkeyPatch) -> None:
    worker.policy = replace(worker.policy, total_timeout=1)
    original = net.connection

    def connection(*args, **kwargs):
        conn = original(*args, **kwargs)
        if stage == "connect":
            conn.connect = lambda: net.sleep(2)
        if stage == "headers":
            get = conn.getresponse

            def late_headers():
                net.sleep(2)
                return get()

            conn.getresponse = late_headers
        return conn

    monkeypatch.setattr(http.client, "HTTPSConnection", connection)
    if stage == "body":
        read = http.client.HTTPResponse.read

        def slow_read(self, amount):
            net.sleep(0.6)
            return read(self, amount)

        monkeypatch.setattr(http.client.HTTPResponse, "read", slow_read)
    if stage == "redirect":
        location = worker.sources["cricsheet-names"].source_url
        worker.sources[KEY] = replace(worker.sources[KEY], redirects=(location,))
        net.queue.append(response(status=302, headers=f"Location: {location}\r\n"))
    elif stage == "retry":
        net.queue.append(response(status=503))
    elif stage == "rate":
        worker._next_request = 2
    else:
        net.queue.append(response())
    with pytest.raises(AcquisitionError, match="deadline"):
        worker.acquire(KEY)
    assert len(net.requests) <= 1
    assert records(worker.workspace)[0]["status"] == "failed"
    assert not list((worker.workspace / "data/downloads/objects").iterdir())


def test_duplicate_manifest_field(worker: Downloader, net: Network) -> None:
    net.queue.append(response())
    worker.acquire(KEY)
    path, = worker.workspace.glob("data/downloads/manifests/*.json")
    path.write_text('{"status":"failed",' + path.read_text()[1:])
    with pytest.raises(AcquisitionError, match="Duplicate manifest field"):
        worker.acquire(KEY)


def test_deadline_inside_blocking_read(worker: Downloader, net: Network,
                                      monkeypatch: pytest.MonkeyPatch) -> None:
    import signal
    import time

    before = signal.getsignal(signal.SIGALRM)
    worker.policy = replace(worker.policy, total_timeout=0.3)
    progress = []

    def trickle(self, amount):
        for _ in range(100):
            progress.append(1)
            time.sleep(0.02)
        pytest.fail("one blocking read defeated total deadline")

    monkeypatch.setattr(http.client.HTTPResponse, "read", trickle)
    net.queue.append(response())
    with pytest.raises(AcquisitionError, match="deadline"):
        worker.acquire(KEY)
    assert 0 < len(progress) < 100
    assert signal.getsignal(signal.SIGALRM) == before
    assert signal.getitimer(signal.ITIMER_REAL) == (0, 0)
    assert not list(worker.workspace.rglob("*.part"))


def test_revision_history_and_local_reuse(worker: Downloader, net: Network,
                                          caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    net.queue.extend([response(), response(b"later"), response(status=403)])
    worker.sources[KEY] = replace(worker.sources[KEY], source_revision="v1")
    first = worker.acquire(KEY)
    worker.sources[KEY] = replace(worker.sources[KEY], source_revision="v2")
    second = worker.acquire(KEY)
    with pytest.raises(AcquisitionError):
        worker.acquire(KEY, refresh=True)
    assert worker.acquire(KEY) == second
    event = json.loads(caplog.records[-1].message)
    assert event["event"] == "cache_hit" and event["reused_at_utc"] >= second["completed_at_utc"]
    assert (worker.workspace / first["local_path"]).read_bytes() == BODY
    assert first["started_at_utc"] <= first["acquired_at_utc"] <= first["completed_at_utc"]
    other = "cricsheet-names"
    worker.sources[other] = replace(worker.sources[other], expected_sha256=SHA)
    reused = worker.acquire(other)
    assert reused["acquired_at_utc"] is None and reused["reused_at_utc"]
    assert all(reused[k] is None for k in ("final_url", "http_status", "etag", "last_modified"))
    assert len(net.requests) == 3


@pytest.mark.parametrize("directory", [
    "data", "data/downloads", "data/downloads/objects", "data/downloads/manifests",
    "data/downloads/extracted",
])
def test_storage_symlinks(worker: Downloader, directory: str) -> None:
    outside = worker.workspace / "unrelated"
    outside.mkdir()
    link = worker.workspace / directory
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(outside)
    with pytest.raises(AcquisitionError, match="directory"):
        if directory.endswith("extracted"):
            download_path = worker.workspace / "unused"
            from data_collection.archives import extract_zip
            extract_zip(download_path, "test", workspace=worker.workspace)
        else:
            worker.acquire(KEY)
    assert not list(outside.iterdir())


@pytest.mark.parametrize("operation", ["download", "extract"])
def test_process_lock_and_forced_stop(worker: Downloader, net: Network, operation: str) -> None:
    """Terminate a real child while it holds the lock and has private staging files."""
    from select import select
    from data_collection.archives import extract_zip

    root = worker.workspace
    archive = root / "fixture"
    with zipfile.ZipFile(archive, "w") as output:
        output.writestr("test.json", BODY)
    program = """
import sys, signal
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from data_collection import archives, download, storage
storage.RESERVE = 0
storage.available_memory = lambda: 3 * storage.GIB
root = Path(sys.argv[2])

def stop():
    print('ready', flush=True)
    signal.pause()

def partial(source, temp, *args):
    temp.write(b'incomplete')
    temp.flush()
    stop()

def interrupted(raw, item, stage):
    (stage / 'partial').write_bytes(b'incomplete')
    stop()

if sys.argv[3] == 'download':
    job = download.Downloader(workspace=root)
    job._request = partial
    job.acquire('cricsheet-people')
else:
    archives._consume = interrupted
    archives.extract_zip(root / 'fixture', 'run', workspace=root)
"""
    cmd = [sys.executable, "-I", "-c", program, str(ROOT / "src"), str(root), operation]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as child:
        try:
            assert select([child.stdout], [], [], 10)[0]
            assert child.stdout.readline() == b"ready\n"
            with pytest.raises(AcquisitionError, match="busy"):
                worker.acquire(KEY)
            with pytest.raises(AcquisitionError, match="busy"):
                extract_zip(archive, "run", workspace=root)
        finally:
            child.kill()
            child.wait(timeout=5)
    assert not records(root) and not (root / "data/downloads/extracted/run").exists()
    orphans = list(root.rglob("*.part" if operation == "download" else "partial"))
    assert len(orphans) == 1
    net.queue.append(response())
    assert worker.acquire(KEY)["sha256"] == SHA
    target = extract_zip(archive, "run", workspace=root)
    assert (target / "test.json").read_bytes() == BODY
    assert orphans[0].read_bytes() == b"incomplete"
