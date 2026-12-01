import hashlib
import io
from pathlib import Path
from typing import Any

import pytest

import bucket


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def test_ensure_file_uses_local_then_cache_then_bucket(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    payload = b"hello-bucket-font"
    expected = digest(payload)
    calls: list[str] = []

    def fake_urlopen(url: str) -> io.BytesIO:
        calls.append(url)
        return io.BytesIO(payload)

    monkeypatch.setattr(bucket.urllib.request, "urlopen", fake_urlopen)
    cache = tmp_path / "cache"
    monkeypatch.setenv(bucket.CACHE_ENV, str(cache))

    first = bucket.ensure_file(str(tmp_path), "osolmaz/compatifont", "bases/x/a.ttf", expected)
    assert first == str(cache / "bases/x/a.ttf")
    assert calls == ["https://huggingface.co/buckets/osolmaz/compatifont/resolve/bases/x/a.ttf"]

    second = bucket.ensure_file(str(tmp_path), "osolmaz/compatifont", "bases/x/a.ttf", expected)
    assert second == first
    assert len(calls) == 1

    local = tmp_path / "bases/x/a.ttf"
    local.parent.mkdir(parents=True)
    local.write_bytes(payload)
    third = bucket.ensure_file(str(tmp_path), "osolmaz/compatifont", "bases/x/a.ttf", expected)
    assert third == str(local)


def test_ensure_file_rejects_mismatched_sha256_and_cleans_part(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(bucket.urllib.request, "urlopen", lambda _url: io.BytesIO(b"corrupt"))
    cache = tmp_path / "cache"
    monkeypatch.setenv(bucket.CACHE_ENV, str(cache))

    with pytest.raises(SystemExit, match="SHA-256"):
        bucket.ensure_file(str(tmp_path), "osolmaz/compatifont", "bases/x/bad.ttf", "0" * 64)
    assert not list((cache / "bases/x").glob("*.part"))


def test_ensure_folder_handles_local_and_bucket_entries(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    local_entry: dict[str, Any] = {"folder": "bases/local", "files": {"a.ttf": "0" * 64}}
    assert bucket.ensure_folder(str(tmp_path), local_entry) == str(tmp_path / "bases/local")

    payload = b"vf-bytes"
    expected = digest(payload)
    monkeypatch.setattr(bucket.urllib.request, "urlopen", lambda _url: io.BytesIO(payload))
    cache = tmp_path / "cache"
    monkeypatch.setenv(bucket.CACHE_ENV, str(cache))

    bucket_entry = {
        "folder": "bases/noto-cjk",
        "bucket": "osolmaz/compatifont",
        "files": {"Noto.ttf": expected},
    }
    resolved = bucket.ensure_folder(str(tmp_path), bucket_entry)
    assert resolved == str(cache / "bases/noto-cjk")
    assert (Path(resolved) / "Noto.ttf").read_bytes() == payload
