"""Build for loopback, serve only the app and API, and reap both on exit."""

import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from contextlib import ExitStack, contextmanager

from ml.common import MODELS, RESULTS, ROOT, read, sha

API = "http://127.0.0.1:8000"
WEB = "http://127.0.0.1:5173"
FRONTEND = ROOT / "frontend"
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def preflight():
    for key in ("fabric", "stitch"):
        graph = MODELS / f"{key}.onnx"
        if not graph.is_file():
            raise SystemExit(
                f"Missing {graph}. Supply the evaluated release files; see docs/BLOCKERS.md."
            )
        if sha(graph) != read(MODELS / f"{key}_test_report.json")["onnx_sha256"]:
            raise SystemExit(f"Wrong {key} graph. Restore the digest-matched release.")
    for port in (8000, 5173):
        with socket.socket() as sock:
            try:
                sock.bind(("127.0.0.1", port))
            except OSError as exc:
                raise SystemExit(
                    f"Loopback port {port} unavailable. Close the previous server."
                ) from exc
    if not (FRONTEND / "node_modules/vite/bin/vite.js").is_file():
        raise SystemExit(
            "Missing frontend dependencies. Run scripts/setup_windows.ps1 first."
        )


@contextmanager
def serve(cmd, cwd, probe):
    process = subprocess.Popen(cmd, cwd=cwd)
    try:
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError(f"Server exited before {probe} was ready")
            try:
                with OPENER.open(probe, timeout=2) as response:
                    if probe.startswith(API) and json.load(response)["status"] != "ok":
                        raise RuntimeError("Both models must be ready")
                    break
            except OSError:
                time.sleep(0.2)
        else:
            raise TimeoutError(probe)
        yield process
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def exercise():
    for endpoint, name, key in (
        ("fabric/detect", "BDFD9_0339.webp", "detections"),
        ("stitch/classify", "K_00_001.jpg", "top_k"),
    ):
        raw = (FRONTEND / "public/samples" / name).read_bytes()
        form = b'--texscan\r\nContent-Disposition: form-data; name="file"; filename="sample"\r\n\r\n'
        req = urllib.request.Request(
            API + "/api/v1/" + endpoint,
            form + raw + b"\r\n--texscan--\r\n",
            {"Content-Type": "multipart/form-data; boundary=texscan", "Origin": WEB},
        )
        with OPENER.open(req, timeout=30) as response:
            data = json.load(response)
            if (
                response.headers.get("Access-Control-Allow-Origin") != WEB
                or not data[key]
            ):
                raise RuntimeError(f"{name}: expected CORS and a live prediction")
            print(name, data["model"]["version"], data["request_id"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="Test both models, then stop"
    )
    parser.add_argument(
        "--test", action="store_true", help="Also run Vitest and Playwright"
    )
    parser.add_argument(
        "--record",
        action="store_true",
        help="Before freeze only: capture HTTP evidence and screenshots",
    )
    args = parser.parse_args()
    if args.record and not args.test:
        parser.error("--record requires --test")
    if args.record and (RESULTS / "local_http.json").exists():
        parser.error("Local release already recorded. Use -Test without -Record.")
    preflight()
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    node = shutil.which("node")
    if not npm or not node:
        raise SystemExit("Node and npm are required. Run scripts/setup_windows.ps1.")
    os.environ.update(
        VITE_API_BASE_URL=API,
        TEXSCAN_FRONTEND_URL=WEB,
        MODEL_DIR=str(MODELS),
        ALLOWED_ORIGINS=f"{WEB},http://localhost:5173",
        npm_config_offline="true",
        TEXSCAN_CAPTURE="1" if args.record else "0",
        NO_PROXY="localhost,127.0.0.1",
    )
    subprocess.run([npm, "run", "build"], cwd=FRONTEND, check=True)
    with ExitStack() as stack:
        api = stack.enter_context(
            serve(
                [
                    sys.executable,
                    "-B",
                    "-m",
                    "uvicorn",
                    "backend.app.main:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "8000",
                    "--no-access-log",
                ],
                ROOT,
                API + "/api/health",
            )
        )
        web = stack.enter_context(
            serve(
                [
                    node,
                    "node_modules/vite/bin/vite.js",
                    "preview",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "5173",
                    "--strictPort",
                ],
                FRONTEND,
                WEB + "/inspect",
            )
        )
        print(f"Ready: {WEB}   API: {API}/api/health   Stop: Ctrl+C", flush=True)
        if args.check or args.test:
            exercise()
            if args.test:
                for script in ("test", "e2e"):
                    subprocess.run([npm, "run", script], cwd=FRONTEND, check=True)
                if args.record:
                    subprocess.run(
                        [
                            sys.executable,
                            "-B",
                            "-m",
                            "scripts.smoke_test",
                            "--url",
                            API,
                            "--origin",
                            WEB,
                            "--record",
                        ],
                        cwd=ROOT,
                        check=True,
                    )
            return
        while api.poll() is None and web.poll() is None:
            time.sleep(0.5)
        raise RuntimeError("One of the servers stopped unexpectedly.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
