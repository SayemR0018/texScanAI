# Verification log

Local results are not public deployment evidence. The isolated local cold
measurement includes fresh Uvicorn startup, model loading and the first
fabric upload. It does not estimate Modal provisioning or network latency.
The public application has not been verified.

## 2026-12-20T15:56:43.384988+00:00 / local HTTP checks

```json
{
  "command": "python scripts/smoke_test.py --url http://127.0.0.1:8000 --origin http://127.0.0.1:5173 --idle-seconds 0",
  "commit": "b988700afec5e32ebecbf35dac947d8d47d06a54",
  "utc": "2026-12-20T15:56:43.384988+00:00",
  "environment": "local",
  "comparisons": [
    {
      "sample": "BDFD9_0151.webp",
      "sha256": "83c1b6f0cd86f6a7558a8db8830b335089613dadeade669c09c3d1c0b2e9569c",
      "request": "0e6d7e89-3f75-4f43-a8b1-25f108310cb4",
      "ms": 653.445300005842
    },
    {
      "sample": "BDFD9_0200.webp",
      "sha256": "68404a251e16ed6c69c8920b5b2cb26518cbac59d566aec8db365edbe9ce7ffc",
      "request": "27f3171c-7c8a-47fb-aae8-913b273524a5",
      "ms": 627.5067999958992
    },
    {
      "sample": "BDFD9_0339.webp",
      "sha256": "6b3cb9ebd8536cab4f0ca440948d5196831a436c7b6362e7815214dc92d2ef65",
      "request": "f7488326-013b-48f8-9edb-8c800efb7be3",
      "ms": 627.6040000084322
    },
    {
      "sample": "BDFD9_0658.jpg",
      "sha256": "3b1a7b601d075c01de1b5e357c78ff2e84a50112820694cf1d99a553d7811249",
      "request": "0d59a414-c975-4f73-a7eb-8dd3956cb3b6",
      "ms": 471.7987999902107
    },
    {
      "sample": "BDFD9_0724.jpg",
      "sha256": "0f42967539f4041443f053abdc01e35226a5fc8a1a1978f9ccfdb00481116f39",
      "request": "6f93d785-7c03-4744-890d-1ef66ac4e85c",
      "ms": 479.8449999943841
    },
    {
      "sample": "BDFD9_1047.jpg",
      "sha256": "2b8fd120ed901738e9720e3ba8f2280656612f9c7850014ec78305a9567bf327",
      "request": "2ca897ea-1663-4228-ab2a-e80d7d19d604",
      "ms": 470.4076000198256
    },
    {
      "sample": "G_01_001.jpg",
      "sha256": "2cc69e743969a7008fe7d67a485d8a348c781957619ba4e663e68f4cabd136e0",
      "request": "f2d74559-58f0-4fe5-a764-7da909da3efa",
      "ms": 35.568099992815405
    },
    {
      "sample": "G_03_001.jpg",
      "sha256": "ab19ec81bca0b4ff1bc9d764773417bd30925c7e4afd7e242caf6a5a3ef733ca",
      "request": "97f40b50-d45c-469b-b68d-3bc7505115fc",
      "ms": 33.12440001172945
    },
    {
      "sample": "G_05_001.jpg",
      "sha256": "9353b8a655658a4dfcfef3d79508e2bf22f8bfb23b2ff9d74d0d45d18667bb65",
      "request": "274d4565-ce02-4e52-88af-ffd2e8a6fc14",
      "ms": 35.46929999720305
    },
    {
      "sample": "G_09_001.jpg",
      "sha256": "266ab8af59f0b4edd4f311c7d7b7df3095bcd7bc897418fe7f164c643b7ee64b",
      "request": "f2aaf054-ca50-4e5a-abfb-63a201d22b15",
      "ms": 33.32119999686256
    },
    {
      "sample": "K_00_001.jpg",
      "sha256": "e66f8a7af0da57d00abd3dba14eaf3276b0ef5aeb5696af4dae48f9310130abc",
      "request": "e4173459-0627-4e70-896a-b7a7d15d3978",
      "ms": 33.19429999100976
    },
    {
      "sample": "K_02_001.jpg",
      "sha256": "56c0fc68e4df8575c26f35a027d210a9d8efa35e51fe14960ab63df5766dc3d3",
      "request": "7176357c-3e6a-4716-9296-fb3e0571f18c",
      "ms": 33.25599999516271
    }
  ],
  "health": {
    "status": "ok",
    "uptime_s": 149.93799999999464,
    "models": {
      "fabric": {
        "loaded": true,
        "version": "fabric-E1-seed0",
        "backend": "onnx"
      },
      "stitch": {
        "loaded": true,
        "version": "stitch-b0-seed0",
        "backend": "onnx"
      }
    }
  },
  "graphs": {
    "fabric": "4326d66f71b476e8659942ab2e7ace59dfae041f5b4c1aaeea90035cd65f0307",
    "stitch": "1d2d683892f5b7daf4ac42b7700fe37cd8e671c38c573deb858e16dacc7dda94"
  },
  "400": "invalid_image",
  "415": "unsupported_type",
  "413": "too_large",
  "allowed": [
    "HTTP/1.1 200 OK",
    "access-control-allow-origin: http://127.0.0.1:5173"
  ],
  "denied": [
    "HTTP/1.1 400 Bad Request"
  ],
  "warm_fabric_ms": [
    590.7353000075091,
    583.4174000192434,
    580.8619000017643,
    579.6670000127051,
    577.2006999759469,
    609.3539999856148,
    625.3804000152741,
    581.5160000056494,
    646.7799000092782,
    574.6345999941695
  ],
  "isolated_process_first_fabric_ms": [
    3233.7736999907065,
    3207.424099993659,
    3164.6897999744397,
    3813.7799000251107,
    3229.676999995718,
    3205.929699994158,
    3221.2373000220396,
    3181.7684000125155,
    3172.0921999949496,
    3134.842800005572
  ]
}
```

## Local release checks / b4ec3523075e43fc90d21eb40b80215fd78adb74

Commands from the project environment:

`python -m pytest -qs backend/tests --cov=backend.app --cov=ml.inference --cov-report=term-missing`

```text
...............Fabric: 30 test images, 40 matched detections
..Stitch: 30 crops, max absolute delta 0.00181151, delta > 1e-5 on 1 crops
.
=============================== tests coverage ================================
_______________ coverage: platform win32, python 3.12.3-final-0 _______________

Name                     Stmts   Miss  Cover   Missing
------------------------------------------------------
backend\app\main.py        110      6    95%   77, 94, 115, 145, 150, 153
backend\app\uploads.py      70      8    89%   28, 65, 68, 71, 73, 90, 92, 96
ml\inference\fabric.py      85     18    79%   28, 46, 48, 56, 59, 89, 95, 103-112, 117, 122-124
ml\inference\stitch.py      48      7    85%   26, 40, 43, 50, 57-59
------------------------------------------------------
TOTAL                      313     39    88%
18 passed in 75.67s (0:01:15)
```

`npm --prefix frontend run e2e`

```text
> texscan@0.1.0 e2e
> playwright test


Running 2 tests using 1 worker

  ok 1 e2e\fabric.spec.ts:5:1 › keyboard stitch inspection uses the live classifier and saves the crop (2.7s)
  ok 2 e2e\fabric.spec.ts:36:1 › fabric uploads match the evaluated local ONNX graph (10.3s)

  2 passed (15.1s)
```

Parity note: an earlier relative/absolute allclose diagnostic failed on `K_00_036.jpg`. The project acceptance check requires identical top label, binary and uncertainty decisions plus absolute probability error below 0.02 for every class. This is not bitwise equivalence. The frozen model and threshold did not change.

Local Lighthouse 13.9.1, 2026-12-20T15:56:29.686Z, `http://127.0.0.1:5173/inspect` (Vite development server, not public performance).

`frontend/node_modules/.bin/lighthouse http://127.0.0.1:5173/inspect --only-categories=accessibility,performance,best-practices,seo --quiet --chrome-flags='--headless --disable-gpu' --output=json --output-path=.cache/lighthouse-local.json`

- performance: 71/100
- accessibility: 100/100
- best-practices: 100/100
- seo: 83/100
