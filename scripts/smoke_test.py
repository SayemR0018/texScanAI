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

from ml.common import DOCS, RESULTS, ROOT, provenance, read, register, save, sha
from ml.inference.fabric import FabricDetector
from ml.inference.stitch import StitchClassifier

FABRIC = "/api/v1/fabric/detect"
STITCH = "/api/v1/stitch/classify"


def preflight(client, origin, allowed):
    results = {}
    for route in (FABRIC, STITCH):
        response = client.options(
            route,
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )
        actual = response.headers.get("access-control-allow-origin")
        assert response.status_code == (200 if allowed else 400)
        assert actual == (origin if allowed else None)
        results[route] = {"status": response.status_code, "allow_origin": actual}
    return results


def origin(value):
    parsed = urlsplit(value.rstrip("/"))
    loopback = parsed.hostname in ("localhost", "127.0.0.1")
    if (
        not parsed.hostname
        or parsed.username is not None
        or parsed.path
        or parsed.query
        or parsed.fragment
        or parsed.scheme not in (("https", "http") if loopback else ("https",))
        or any(c.isspace() for c in value)
    ):
        raise ValueError(
            "Supply a bare HTTPS origin without credentials (HTTP allowed on loopback)"
        )
    return parsed.geturl()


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
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    url = origin(args.url)
    frontend = origin(args.origin)
    local = urlsplit(url).hostname in ("localhost", "127.0.0.1")
    source = provenance(
        f"python -m scripts.smoke_test --url {url} --origin {frontend} --idle-seconds {args.idle_seconds}"
        + (" --record" if args.record else "")
    )
    evidence = {
        **source,
        "environment": "local" if local else "remote",
        "comparisons": [],
    }
    samples = ROOT / "frontend/public/samples"
    detector = FabricDetector()
    classifier = StitchClassifier()
    with httpx.Client(
        base_url=url, timeout=110, headers={"Origin": frontend}, trust_env=not local
    ) as client:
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
            assert info[name]["evaluation"] == read(
                RESULTS / f"{name}_test_report.json"
            )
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
        evidence["allowed"] = preflight(client, frontend, True)
        evidence["denied"] = preflight(client, "https://not-allowed.invalid", False)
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
    print(
        "Compared",
        len(evidence["comparisons"]),
        "live uploads. Invalid, oversized and CORS checks passed.",
    )
    if not args.record:
        print(json.dumps(evidence, indent=2))
        return
    if local:
        path = RESULTS / "local_http.json"
        if path.exists():
            raise FileExistsError(path)
        save(path, evidence)
        register(source, [path])
        return
    with (DOCS / "DEPLOYMENT_EVIDENCE.md").open("a", encoding="utf-8") as f:
        f.write(
            f"\n## {source['utc']} / {evidence['environment']} HTTP checks\n\n```json\n{json.dumps(evidence, indent=2)}\n```\n"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--origin", default="http://127.0.0.1:5173")
    parser.add_argument("--idle-seconds", type=int, default=0)
    parser.add_argument("--record", action="store_true")
    smoke(parser.parse_args())
