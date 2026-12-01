"""bucket.py: downloads and SHA-256-verifies open base or built font files stored in a public
Hugging Face Bucket (`https://huggingface.co/buckets/<BUCKET>/resolve/<PATH>`) into a local cache.

Used by `build.py`, `fonts.py`, and `cover.py` for large East Asian base fonts (35-58 MB variable
TTFs) and built East Asian `.ttf` faces so Git stays text-only for East Asian families while every
build and CDN assembly stays 100% reproducible and hash-verified.
"""

import hashlib
import os
import urllib.request
from collections.abc import Mapping
from typing import Any

BUCKET_URL = "https://huggingface.co/buckets/{bucket}/resolve/{relpath}"
CACHE_ENV = "COMPATIFONT_BUCKET_CACHE"


def sha256(path: str) -> str:
    """Lowercase hex SHA-256 of the file at `path`."""
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        for chunk in iter(lambda: file.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def cache_root(root: str) -> str:
    """Local cache folder for bucket-hosted files."""
    return os.environ.get(CACHE_ENV) or os.path.join(root, "target", "bucket-cache")


def ensure_file(root: str, bucket: str, relpath: str, expected_sha256: str) -> str:
    """Returns a local path to `relpath` whose SHA-256 equals `expected_sha256`, checking `root`,
    the local bucket cache, and finally downloading from the public HF Bucket `bucket`."""
    local = os.path.join(root, relpath)
    if os.path.isfile(local) and sha256(local) == expected_sha256:
        return local
    cached = os.path.join(cache_root(root), relpath)
    if os.path.isfile(cached) and sha256(cached) == expected_sha256:
        return cached
    os.makedirs(os.path.dirname(cached), exist_ok=True)
    url = BUCKET_URL.format(bucket=bucket, relpath=relpath)
    part = f"{cached}.{os.getpid()}.part"
    try:
        with urllib.request.urlopen(url) as response, open(part, "wb") as out:
            for chunk in iter(lambda: response.read(1 << 20), b""):
                out.write(chunk)
        actual = sha256(part)
        if actual != expected_sha256:
            raise SystemExit(
                f"{relpath} from bucket {bucket}: SHA-256 {actual}, not {expected_sha256}"
            )
        os.replace(part, cached)
    except BaseException:
        if os.path.exists(part):
            os.remove(part)
        raise
    return cached


def ensure_folder(root: str, entry: Mapping[str, Any]) -> str:
    """Returns the local folder holding every file of a recipe part `entry`, downloading any
    missing files from `entry['bucket']` when declared."""
    folder = os.path.join(root, entry["folder"])
    bucket_id = entry.get("bucket")
    if not bucket_id:
        return folder
    target = os.path.join(cache_root(root), entry["folder"])
    for name, expected in entry["files"].items():
        ensure_file(root, bucket_id, f"{entry['folder']}/{name}", expected)
    return (
        folder if all(os.path.isfile(os.path.join(folder, n)) for n in entry["files"]) else target
    )
