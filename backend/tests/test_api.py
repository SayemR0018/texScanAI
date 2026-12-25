import asyncio
import io
import logging
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi import HTTPException, Request
from fastapi.testclient import TestClient
from PIL import Image

from backend.app.main import Settings, create_app
from backend.app.uploads import receive_image
from ml.common import MODELS, ROOT, read, save

DATA = Path(__file__).parent / "data"
ENDPOINT = "/api/v1/fabric/detect"
STITCH = "/api/v1/stitch/classify"
ERRORS = {
    400: "invalid_image",
    413: "too_large",
    415: "unsupported_type",
    422: "validation",
    429: "rate_limit",
    500: "internal",
    503: "not_ready",
}


def check_error(response, status):
    assert response.status_code == status
    assert response.headers["content-type"] == "application/json"
    payload = response.json()
    assert set(payload) == {"error"}
    assert set(payload["error"]) == {"code", "message"}
    assert payload["error"]["code"] == ERRORS[status]
    assert isinstance(payload["error"]["message"], str) and payload["error"]["message"]


@pytest.fixture(scope="module")
def client():
    with TestClient(create_app()) as api:
        yield api


def test_readiness_and_models(client):
    status = client.get("/api/health").json()["models"]["fabric"]
    info = client.get("/api/models").json()["fabric"]
    assert status == {"backend": "onnx", "loaded": True, "version": info["version"]}
    assert info["sha256"] == info["evaluation"]["onnx_sha256"]
    for key, model in client.get("/api/models").json().items():
        assert model["evaluation"] == read(
            ROOT / f"docs/results/{key}_test_report.json"
        )


def test_classifier(client):
    assert client.get("/api/health").json()["status"] == "ok"
    data = (DATA / "K_00_001.jpg").read_bytes()
    result = client.post("/api/v1/stitch/classify", files={"file": data})
    assert result.status_code == 200
    body = result.json()
    assert body["predicted_class"] == body["top_k"][0]["class_name"]
    assert len(body["top_k"]) == 3
    probs = [r["probability"] for r in body["top_k"]]
    assert probs == sorted(probs, reverse=True)
    assert 0 <= body["binary"]["defect_probability"] <= 1
    threshold = client.get("/api/models").json()["stitch"]["threshold"]
    assert body["is_uncertain"] == (probs[0] < threshold)


def test_detect(client):
    data = (DATA / "BDFD9_0339.webp").read_bytes()
    response = client.post(
        ENDPOINT, files={"file": ("photo.bin", data, "application/octet-stream")}
    )
    assert response.status_code == 200
    result = response.json()
    assert result["request_id"] and result["inference_ms"] > 0 and result["detections"]
    dims = [result["image"]["width"], result["image"]["height"]] * 2
    for detection in result["detections"]:
        normalized = detection["bbox_xyxy_norm"]
        assert all(0 <= v <= 1 for v in normalized)
        assert detection["bbox_xyxy_px"] == pytest.approx(
            [d * v for d, v in zip(dims, normalized, strict=True)]
        )
    high = client.post(ENDPOINT + "?conf=1", files={"file": data})
    assert high.json()["detections"] == []


@pytest.mark.parametrize(
    ("code", "data"),
    [
        (415, b"not a photo"),
        (400, b""),
        (400, (DATA / "BDFD9_0658.jpg").read_bytes()[:100]),
        (413, b"x" * (10 * 1024 * 1024 + 1)),
    ],
)
def test_rejections(client, code, data):
    response = client.post(
        ENDPOINT, files={"file": ("renamed.jpg", data, "image/jpeg")}
    )
    check_error(response, code)


def test_validation(client):
    check_error(client.post(ENDPOINT + "?conf=0.01", files={"file": b"a"}), 422)
    check_error(client.post(ENDPOINT, files={"wrong": b"a"}), 422)
    check_error(client.post(ENDPOINT), 422)
    check_error(client.post(ENDPOINT + "?conf=1.1"), 422)
    check_error(client.post(STITCH, files=[("file", b"a"), ("file", b"b")]), 422)


def test_cors(client):
    for origin, status in [
        ("http://localhost:5173", 200),
        ("https://other.invalid", 400),
    ]:
        response = client.options(
            ENDPOINT,
            headers={"Origin": origin, "Access-Control-Request-Method": "POST"},
        )
        assert response.status_code == status
        assert response.headers.get("access-control-allow-origin") == (
            origin if status == 200 else None
        )


def test_stream_cap_and_throttle():
    with TestClient(create_app(Settings(rate_limit=1, max_upload_mb=1))) as client:

        def blocks():
            yield b'--test\r\nContent-Disposition: form-data; name="file"; filename="test.png"\r\n\r\n'
            yield b"x" * 1024 * 1024
            yield b"x\r\n--test--\r\n"

        r = client.post(
            ENDPOINT,
            content=blocks(),
            headers={"Content-Type": "multipart/form-data; boundary=test"},
        )
        check_error(r, 413)
        check_error(client.post(ENDPOINT), 429)


def test_generic_failure(monkeypatch, caplog):
    def fail(*args, **kwargs):
        raise RuntimeError("internal detail")

    monkeypatch.setattr("backend.app.main.decode", fail)
    with TestClient(create_app()) as client:
        result = client.post(
            ENDPOINT,
            files={
                "file": ("private-name.jpg", (DATA / "BDFD9_0658.jpg").read_bytes())
            },
            headers={"Origin": "http://127.0.0.1:5173"},
        )
        check_error(result, 500)
        assert result.headers["access-control-allow-origin"] == "http://127.0.0.1:5173"
        assert "request_failed" in caplog.text
        for private in ("internal detail", "private-name.jpg", "Traceback"):
            assert private not in result.text + caplog.text


@pytest.mark.parametrize(
    "origin", ["*", "https://*.invalid", "null", "https://example.org/inspect"]
)
def test_origins_must_be_exact(origin):
    with pytest.raises(ValueError):
        create_app(Settings(allowed_origins=origin))


def test_receive_stops_reading_before_end_of_stream():
    # TestClient can coalesce generators into a single body. Supply ASGI
    # messages directly and fail if the parser drains the excess upload.
    chunks = iter(
        [
            b'--b\r\nContent-Disposition: form-data; name="file"; filename="x"\r\n\r\n',
            b"x" * 50,
        ]
    )

    async def receive():
        return {"type": "http.request", "body": next(chunks), "more_body": True}

    req = Request(
        {
            "type": "http",
            "headers": [(b"content-type", b"multipart/form-data; boundary=b")],
        },
        receive,
    )
    with pytest.raises(HTTPException) as exc:
        asyncio.run(receive_image(req, 32))
    assert exc.value.status_code == 413


def test_orientation_and_no_private_logging(client, caplog, monkeypatch):
    caplog.set_level(logging.INFO)
    raw = io.BytesIO()
    exif = Image.Exif()
    exif[274] = 6
    exif[270] = "private-photo-description"
    Image.new("RGB", (84, 48)).save(raw, "JPEG", exif=exif)

    def forbidden(*args, **kwargs):
        pytest.fail("Upload spooled to disk")

    monkeypatch.setattr("tempfile.SpooledTemporaryFile", forbidden)
    monkeypatch.setattr("starlette.formparsers.SpooledTemporaryFile", forbidden)
    monkeypatch.setattr("PIL.Image.Image.save", forbidden)
    for endpoint in (ENDPOINT, STITCH):
        result = client.post(
            endpoint, files={"file": ("private-file.jpg", raw.getvalue())}
        )
        assert result.status_code == 200
        assert result.json()["image"] == {"width": 48, "height": 84}
    assert (
        "private-file" not in caplog.text
        and "private-photo-description" not in caplog.text
    )


def test_pixel_limit_and_animated_image():
    with TestClient(create_app(Settings(max_image_pixels=64))) as api:
        raw = io.BytesIO()
        Image.new("RGB", (9, 8)).save(raw, "PNG")
        check_error(api.post(STITCH, files={"file": raw.getvalue()}), 413)
        raw = io.BytesIO()
        Image.new("RGB", (4, 4)).save(
            raw, "PNG", save_all=True, append_images=[Image.new("RGB", (4, 4), "white")]
        )
        check_error(api.post(STITCH, files={"file": raw.getvalue()}), 415)


def test_partial_startup_and_inconsistent_report(tmp_path):
    for path in MODELS.glob("fabric*"):
        shutil.copyfile(path, tmp_path / path.name)
    config = Settings(model_dir=tmp_path)
    with TestClient(create_app(config)) as api:
        assert api.get("/api/health").json()["status"] == "partial"
        assert set(api.get("/api/models").json()) == {"fabric"}
        check_error(api.post(STITCH), 503)
    path = tmp_path / "fabric_test_report.json"
    save(path, {**read(path), "threshold": -1})
    with pytest.raises(ValueError, match="threshold"), TestClient(create_app(config)):
        pytest.fail("Mismatched report accepted")


def test_startup_once_without_training_frameworks_or_file_writes():
    # Isolated interpreter: pytest itself imports ML-only modules. Audit all
    # Python file opens for writes during two real requests after startup.
    subprocess.run(
        [
            sys.executable,
            "-B",
            "-c",
            """
import os, sys
from fastapi.testclient import TestClient
from backend.app import main
from ml.common import ROOT
data = (ROOT / 'backend/tests/data/K_00_001.jpg').read_bytes()
writes = []
def audit(event, args):
    if event == 'open' and args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT):
        writes.append(event)
def no_reload(*args, **kwargs):
    raise AssertionError('Model reloaded')
with TestClient(main.create_app()) as api:
    main.FabricDetector = main.StitchClassifier = no_reload
    sys.addaudithook(audit)
    for route in ('fabric/detect', 'stitch/classify'):
        assert api.post('/api/v1/' + route, files={'file': data}).status_code == 200
    assert not writes
    assert not {'torch', 'torchvision', 'ultralytics'} & set(sys.modules)
""",
        ],
        check=True,
        cwd=ROOT,
    )
