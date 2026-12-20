from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.main import Settings, create_app

DATA = Path(__file__).parent / "data"
ENDPOINT = "/api/v1/fabric/detect"


@pytest.fixture(scope="module")
def client():
    with TestClient(create_app()) as api:
        yield api


def test_readiness_and_models(client):
    status = client.get("/api/health").json()["models"]["fabric"]
    info = client.get("/api/models").json()["fabric"]
    assert status == {"backend": "onnx", "loaded": True, "version": info["version"]}
    assert info["sha256"] == info["evaluation"]["onnx_sha256"]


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
    assert response.status_code == code
    assert set(response.json()["error"]) == {"code", "message"}


def test_validation(client):
    assert client.post(ENDPOINT + "?conf=0.01", files={"file": b"a"}).status_code == 422
    assert client.post(ENDPOINT, files={"wrong": b"a"}).status_code == 422
    assert client.post(ENDPOINT).status_code == 422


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
        assert r.status_code == 413
        assert client.post(ENDPOINT).status_code == 429


def test_generic_failure(monkeypatch):
    def fail(*args, **kwargs):
        raise RuntimeError("internal detail")

    monkeypatch.setattr("backend.app.main.decode", fail)
    with TestClient(create_app(), raise_server_exceptions=False) as client:
        result = client.post(
            ENDPOINT, files={"file": (DATA / "BDFD9_0658.jpg").read_bytes()}
        )
        assert result.status_code == 500 and "internal detail" not in result.text
        assert result.json()["error"]["code"] == "internal"
