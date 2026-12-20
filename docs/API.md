# Local inference API

Run the ASGI entry point as shown in the [README](../README.md). OpenAPI
is available at `/docs`. The service reads `.env` once at startup. The
runtime requires the graph, matching configuration and evaluation report
under `MODEL_DIR`. The graph digest is verified before requests are served.

| Route | Behavior |
|---|---|
| `GET /api/health` | Uptime and per-model readiness. `partial` means at least one model is unavailable. |
| `GET /api/models` | Configuration, classes, training history and generated evaluation reports for loaded models. |
| `POST /api/v1/fabric/detect` | Multipart `file`, optional `conf` from the configured floor through one. |
| `POST /api/v1/stitch/classify` | Multipart `file`. Returns ranked `top_k`, `predicted_class`, `is_uncertain`, `binary.defect_probability`, model identity, image size, latency, request ID and notes. Returns `503` when the classifier is not loaded. |

The fabric response includes a request ID, graph identity, oriented image
size, forward latency in milliseconds, returned confidence floor, initial
display threshold, detections and scope notes. A detection includes class
ID, class name, confidence and `[left, top, right, bottom]` in both original
oriented pixels and normalized coordinates. The display cutoff filters
already returned predictions. Inference time excludes network and decoding.

Errors have the shape `{"error":{"code":"...","message":"..."}}`.
Empty or corrupt images return `400`, file-size or pixel-limit violations
`413`, unsupported formats `415`, malformed forms or invalid confidence
`422`, throttling `429`, and internal failures `500`. JPEG, PNG and still
WebP are decoded from bytes, not trusted by extension. The parser checks
the streamed file size even when there is no Content-Length, bounds multipart
overhead, and does not spool files to disk. The in-memory limit is per
client address per minute per process; it is not a distributed quota.
Configure exact frontend origins, not a wildcard, in `ALLOWED_ORIGINS`.
