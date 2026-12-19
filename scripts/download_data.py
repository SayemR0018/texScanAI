"""Fetch the versioned Mendeley Download All archives, or import a local ZIP."""

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlparse
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "ml/datasets"
RAW = DATA / "raw"
RECORDS = {"bdfd9": ("z49cc7zvfc", 3), "stitchingnet": ("6tdthsjgfc", 1)}
# Mendeley public-api/datasets/z49cc7zvfc/files?folder_id=root&version=3
BDFD_HASH = "fe07759078d138b87d0f7fd5511476f4efc4f985095741daa60f83af9139a539"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fetch(name, workers):
    record, version = RECORDS[name]
    path = RAW / f"{name}-{version}.zip"
    if path.exists():
        return path
    endpoint = f"https://data.mendeley.com/public-api/zip/{record}/download/{version}"
    lock = threading.Lock()
    expires, url = 0, ""

    def signed_url():
        nonlocal expires, url
        # Download All redirects expire after five minutes, often mid-transfer.
        with lock:
            if time.monotonic() >= expires:
                for attempt in range(5):
                    headers = subprocess.check_output(
                        [
                            "curl",
                            "-fsS",
                            "--retry",
                            "5",
                            "-D",
                            "-",
                            "-o",
                            "-",
                            endpoint,
                        ],
                        text=True,
                    )
                    redirect = re.search(r"(?im)^location: (https://\S+)", headers)
                    if redirect:
                        break
                    time.sleep(10 * 2**attempt)
                else:
                    raise RuntimeError("Download All unavailable. Supply --zip-path.")
                url = redirect[1]
                if not urlparse(url).hostname.endswith(".amazonaws.com"):
                    raise RuntimeError("Unexpected download host")
                expires = time.monotonic() + 190
            return url

    def read_range(start, end, dest):
        # Feed the temporary redirect through stdin rather than printing signed URLs.
        result = subprocess.run(
            [
                "curl",
                "-fsS",
                "--retry",
                "5",
                "--retry-all-errors",
                "--connect-timeout",
                "20",
                "--speed-limit",
                "1024",
                "--speed-time",
                "45",
                "-D",
                "-",
                "-r",
                f"{start}-{end}",
                "-o",
                str(dest),
                "-K",
                "-",
            ],
            input=f'url = "{signed_url()}"\n',
            capture_output=True,
            text=True,
            check=False,
        )
        match = re.search(
            rf"(?i)content-range: bytes {start}-{end}/(\d+)", result.stdout
        )
        if result.returncode or not match or dest.stat().st_size != end - start + 1:
            raise RuntimeError(
                f"Range {start}-{end} failed. Rerun to resume or use --zip-path."
            )
        return int(match[1]), re.findall(r'(?i)etag: "([\w-]+)"', result.stdout)[-1]

    size, tag = read_range(0, 0, path.with_suffix(".probe"))
    chunks = RAW / f"{name}-{tag}"
    chunks.mkdir(exist_ok=True)
    step = 2**21

    def part(start):
        dest = chunks / str(start)
        end = min(start + step, size) - 1
        if not dest.exists() or dest.stat().st_size != end - start + 1:
            partial = dest.with_suffix(".part")
            if read_range(start, end, partial) != (size, tag):
                raise RuntimeError("Archive changed during transfer")
            partial.replace(dest)
        return dest

    print(f"{name}: {size} bytes, ETag {tag}", flush=True)
    tmp = path.with_suffix(".assembling")
    with ThreadPoolExecutor(workers) as pool, tmp.open("wb") as out:
        for i, dest in enumerate(pool.map(part, range(0, size, step))):
            with dest.open("rb") as f:
                shutil.copyfileobj(f, out)
            if i % 20 == 0:
                print(f"{out.tell()}/{size}", flush=True)
    tmp.replace(path)
    return path


def acquire(name, source, workers):
    RAW.mkdir(parents=True, exist_ok=True)
    path = source.resolve() if source else fetch(name, workers)
    info = {"record": RECORDS[name], "archive_sha256": digest(path)}
    dest = DATA / name
    marker = dest / ".source.json"
    if marker.exists():
        previous = json.loads(marker.read_text())
        if previous["archive_sha256"] == info["archive_sha256"] or (
            name == "bdfd9"
            and previous.get("file_sha256") == info["archive_sha256"] == BDFD_HASH
        ):
            print("Already extracted:", previous)
            return
        raise ValueError("Different source already extracted")
    if name == "bdfd9":
        if info["archive_sha256"] != BDFD_HASH:
            with ZipFile(path) as outer:
                (inner,) = [f for f in outer.namelist() if f.endswith("BDFD9_v3.zip")]
                path = RAW / "BDFD9_v3.inner.zip"
                if source and path == source.resolve():
                    raise ValueError("Use a different filename for the outer archive")
                with outer.open(inner) as f, path.open("wb") as out:
                    shutil.copyfileobj(f, out)
        if digest(path) != BDFD_HASH:
            raise ValueError("BDFD9 v3 SHA-256 mismatch")
        info["file_sha256"] = BDFD_HASH
    print(info)
    with ZipFile(path) as z:
        for item in z.infolist():
            if item.is_dir() or item.filename.startswith("__MACOSX/"):
                continue
            target = (dest / item.filename).resolve()
            if not target.is_relative_to(dest) or item.file_size > 100_000_000:
                raise ValueError(item.filename)
            target.parent.mkdir(exist_ok=True, parents=True)
            with z.open(item) as f, target.open("wb") as out:
                shutil.copyfileobj(f, out)
    marker.write_text(json.dumps(info, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", choices=RECORDS)
    parser.add_argument("--zip-path", type=Path)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    acquire(args.dataset, args.zip_path, args.workers)
