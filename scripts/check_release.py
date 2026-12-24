"""Local pre-push guard. Never print matching text, values, or environment data."""

import io
import re
import subprocess
import sys
import zipfile

from ml.common import ROOT

RULES = {
    "private-key": rb"-----BEGIN (?:OPENSSH |RSA |EC |DSA |ENCRYPTED )?PRIVATE KEY-----",
    "service-key": rb"\b(?:gh[pousr]_[A-Za-z0-9_]{30,}|github_pat_[\w]{40,}|(?:AKIA|ASIA)[A-Z0-9]{16}|xox[baprs]-[\w-]{20,}|sk-(?:proj-)?[\w-]{30,}|(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{20,}|AIza[\w-]{35}|hf_[a-zA-Z0-9]{24,}|a[ks]-[A-Za-z0-9]{30,})\b",
    "credential-url": rb"(?i)\b(?:https?|postgres(?:ql)?|mongodb(?:\+srv)?|redis)://[^/\s:@]{1,80}:[^/\s@]{4,}@",
    "literal-credential": rb"""(?i)\b(?:api[_-]?key|password|client[_-]?secret|(?:[a-z0-9_]{1,64}_)?token(?:_secret|_id)?)["']?\s*[:=]\s*["']?[A-Za-z0-9_+/.-]{16,}["']?(?:[\s,;}]|$)""",
    "authorization": rb"(?i)\bauthorization[\"']?\s*[:=]\s*[\"']?(?:Bearer|Basic)\s+[\w=./+-]{16,}",
}
PATTERNS = {name: re.compile(pattern) for name, pattern in RULES.items()}
RAW = re.compile(
    r"(?i)(?:^|/)(?:(?:\.venv|node_modules|\.cache|ml/(?:runs|checkpoints))/"
    r"|ml/datasets/(?!stitchingnet/splits\.json$)|\.env(?!\.example$)(?:\.|$)"
    r"|\.modal(?:\.|$))|\.(?:pt|pth|onnx|pem|pfx|key)$"
)


def findings(data):
    return [label for label, detector in PATTERNS.items() if detector.search(data)]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def inspect(name, data, errors, *, archive=True):
    if RAW.search(name) or len(data) >= 100 * 1024**2:
        errors.append((name, "excluded path or GitHub file-size limit"))
    for rule in findings(data):
        errors.append((name, rule))
    if name.endswith(".zip"):
        if not archive or name != "paper/texscan-arxiv.zip":
            errors.append((name, "unexpected archive"))
        else:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                for entry in z.infolist():
                    if entry.file_size > 25 * 1024**2:
                        errors.append((name, "unexpected source size"))
                        continue
                    inspect(entry.filename, z.read(entry), errors, archive=False)


def check():
    errors = []
    refs = git("rev-list", "--objects", "--all").splitlines()
    ids = [line.split(b" ", 1)[0] for line in refs]
    counts = {"blob": 0, "commit": 0, "tag": 0}
    largest = 0
    # Batch input through a project-local temporary stream to avoid a pipe deadlock.
    import tempfile

    cache = ROOT / ".cache"
    cache.mkdir(exist_ok=True)
    with tempfile.TemporaryFile(dir=cache) as commands:
        commands.write(b"\n".join(ids) + b"\n")
        commands.seek(0)
        with subprocess.Popen(
            ["git", "cat-file", "--batch"],
            cwd=ROOT,
            stdin=commands,
            stdout=subprocess.PIPE,
        ) as proc:
            for line in refs:
                obj, kind, size = proc.stdout.readline().split()
                data = proc.stdout.read(int(size))
                if proc.stdout.read(1) != b"\n" or not line.startswith(obj):
                    raise RuntimeError("Incomplete Git object scan")
                kind = kind.decode()
                if kind in counts:
                    counts[kind] += 1
                    label = (
                        line.partition(b" ")[2].decode(errors="replace")
                        or obj[:12].decode()
                    )
                    if kind == "blob":
                        largest = max(largest, len(data))
                    inspect(label, data, errors)
            if proc.wait():
                raise RuntimeError("git cat-file failed")
    files = git("ls-files", "--cached", "--others", "--exclude-standard", "-z").split(
        b"\0"
    )
    for raw in filter(None, files):
        name = raw.decode()
        path = ROOT / name
        if not path.resolve().is_relative_to(ROOT) or not path.is_file():
            errors.append((name, "not a readable project file"))
            continue
        inspect(name, path.read_bytes(), errors)
    for item in (
        ".env",
        ".env.local",
        ".venv/x",
        ".modal.toml",
        "frontend/node_modules/x",
        "ml/datasets/raw/x",
        "ml/checkpoints/x",
        "ml/runs/x",
        "deploy/models/x.onnx",
    ):
        if subprocess.call(["git", "check-ignore", "-q", "--", item], cwd=ROOT):
            errors.append((item, "ignore rule missing"))
    if "GNU AFFERO GENERAL PUBLIC LICENSE" not in (ROOT / "LICENSE").read_text():
        errors.append(("LICENSE", "license"))
    if not (ROOT / "THIRD_PARTY_NOTICES.md").stat().st_size:
        errors.append(("THIRD_PARTY_NOTICES.md", "notices"))
    print(
        counts, "largest Git blob:", largest, "bytes; worktree files:", len(files) - 1
    )
    if errors:
        for name, reason in sorted(set(errors)):
            print("Review:", name, reason, "(values redacted)")
        return 1
    print(
        "No configured secret signature or release exclusion found. This is not proof of absence."
    )
    return 0


if __name__ == "__main__":
    sys.exit(check())
