"""Compare live HTTP results with the local releases; never populate history here."""

import argparse
import json
import subprocess
import sys
import time
from urllib.parse import urlsplit

import httpx
import numpy as np
from PIL import Image

from ml.common import DOCS, ROOT, provenance, sha
from ml.inference.fabric import FabricDetector
from ml.inference.stitch import StitchClassifier

FABRIC = "/api/v1/fabric/detect"
STITCH = "/api/v1/stitch/classify"


def preflight(url, origin, allowed):
    response = subprocess.check_output(
        [
            "curl",
            "-sS",
            "-i",
            "--max-time",
            "100",
            "-X",
            "OPTIONS",
            url + FABRIC,
            "-H",
            f"Origin: {origin}",
            "-H",
            "Access-Control-Request-Method: POST",
        ],
        text=True,
    )
    lines = [
        s
        for s in response.splitlines()
        if s.lower().startswith(("http/", "access-control-allow-origin:"))
    ]
    assert f" {200 if allowed else 400}" in lines[-2 if allowed else -1], lines
    assert (f"access-control-allow-origin: {origin}" in response.lower()) == allowed
    return lines


def request(client, path, sample):
    t = time.perf_counter()
    response = client.post(path, files={"file": (sample.name, sample.read_bytes())})
    elapsed = (time.perf_counter() - t) * 1000
    response.raise_for_status()
    return response.json(), elapsed


def local_cold(sample):
    # Include process creation, imports, model startup and first API response.
    t = time.perf_counter()
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "backend.app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "18087",
            "--no-access-log",
        ],
        cwd=ROOT,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        for line in proc.stderr:
            if "Uvicorn running on" in line:
                break
        else:
            raise RuntimeError("Isolated local server did not start")
        with httpx.Client(base_url="http://127.0.0.1:18087", timeout=90) as client:
            body, _ = request(client, FABRIC, sample)
            assert body["model"]["sha256_short"]
        return (time.perf_counter() - t) * 1000
    finally:
        proc.terminate()
        proc.wait(timeout=20)


def smoke(args):
    url = args.url.rstrip("/")
    if urlsplit(url).query or urlsplit(url).username or urlsplit(url).fragment:
        raise ValueError("Supply a bare backend URL without credentials")
    local = urlsplit(url).hostname in ("localhost", "127.0.0.1")
    source = provenance(
        f"python scripts/smoke_test.py --url {url} --origin {args.origin} --idle-seconds {args.idle_seconds}"
    )
    evidence = {
        **source,
        "environment": "local" if local else "remote",
        "comparisons": [],
    }
    samples = ROOT / "frontend/public/samples"
    detector = FabricDetector()
    classifier = StitchClassifier()
    with httpx.Client(base_url=url, timeout=110) as client:
        health = client.get("/api/health").raise_for_status().json()
        assert health["status"] == "ok"
        evidence["health"] = health
        info = client.get("/api/models").raise_for_status().json()
        evidence["graphs"] = {k: m["sha256"] for k, m in info.items()}
        for name, model, endpoint, pattern in (
            ("fabric", detector, FABRIC, "BDFD9_*"),
            ("stitch", classifier, STITCH, "[GK]_*.jpg"),
        ):
            assert info[name]["sha256"] == model.info["sha256"]
            files = sorted(samples.glob(pattern))
            assert len(files) >= 5
            for path in files:
                with Image.open(path) as im:
                    expected = model.predict(im)
                actual, elapsed = request(client, endpoint, path)
                assert actual["model"] == expected["model"]
                if name == "fabric":
                    assert actual["image"] == expected["image"]
                    for a, b in zip(
                        actual["detections"], expected["detections"], strict=True
                    ):
                        assert a["class_id"] == b["class_id"]
                        for field in ("bbox_xyxy_norm", "confidence"):
                            np.testing.assert_allclose(a[field], b[field], atol=1e-4)
                else:
                    assert actual["predicted_class"] == expected["predicted_class"]
                    assert actual["is_uncertain"] == expected["is_uncertain"]
                    for a, b in zip(actual["top_k"], expected["top_k"], strict=True):
                        assert a["class_name"] == b["class_name"]
                        assert abs(a["probability"] - b["probability"]) < 0.02
                evidence["comparisons"].append(
                    {
                        "sample": path.name,
                        "sha256": sha(path),
                        "request": actual["request_id"],
                        "ms": elapsed,
                    }
                )
        for status, payload in [
            (400, b"\xff\xd8bad"),
            (415, b"text"),
            (413, b"x" * (10 * 1024 * 1024 + 1)),
        ]:
            res = client.post(FABRIC, files={"file": ("file.jpg", payload)})
            assert res.status_code == status, res.status_code
            evidence[str(status)] = res.json()["error"]["code"]
        evidence["allowed"] = preflight(url, args.origin, True)
        evidence["denied"] = preflight(url, "https://not-allowed.invalid", False)
        sample = next(samples.glob("BDFD9_0339*"))
        evidence["warm_fabric_ms"] = [
            request(client, FABRIC, sample)[1] for _ in range(10)
        ]
        if local:
            evidence["isolated_process_first_fabric_ms"] = [
                local_cold(sample) for _ in range(10)
            ]
        elif args.idle_seconds:
            # Idle time is not proof of scale-to-zero. Verify container turnover in provider logs.
            evidence["after_idle_ms"] = []
            for _ in range(10):
                time.sleep(args.idle_seconds)
                evidence["after_idle_ms"].append(request(client, FABRIC, sample)[1])
    print(json.dumps(evidence, indent=2))
    with (DOCS / "DEPLOYMENT_EVIDENCE.md").open("a", encoding="utf-8") as f:
        f.write(
            f"\n## {source['utc']} / {evidence['environment']} HTTP checks\n\n```json\n{json.dumps(evidence, indent=2)}\n```\n"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--origin", default="http://127.0.0.1:5173")
    parser.add_argument("--idle-seconds", type=int, default=0)
    smoke(parser.parse_args())
