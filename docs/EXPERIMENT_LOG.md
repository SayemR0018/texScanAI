# Experiment log

**Reading the historical entries:** training "Completed" and "Frozen"
headings reuse the launch timestamp of their run. They are not finish
timestamps. Wall times and validation optima are in the run JSONs. The
pre-test detector decision is separately committed; for stitch only the
policy and code were committed in advance, not the selected values.
See [independent chronology and reproduction](EVALUATION_REPORT.md).

The first seed-one detector attempt was interrupted and a separate restart
completed. The final local seed-two CSV stops at epoch 77, trainer time
2,451.11 s; no completion record exists. Neither interrupted attempt is
counted as a finished run. No run was restarted in the final review.
The original RSS entry is superseded: it sampled after calls in one
interpreter, not the two-process high-water measurement now in the manifest.

## Local environment

Python platform, Windows GlobalMemoryStatusEx, Get-CimInstance, shutil.disk_usage, nvidia-smi and node -v:

```json
{
  "timestamp": "2026-12-19T19:11:40.749488+00:00",
  "commit": "89923dc00f514bde209871f42f79129c49b9d246",
  "os": "Windows-11-10.0.26300-SP0",
  "cpu": "AMD Ryzen 5 7535HS with Radeon Graphics",
  "threads": 12,
  "ram_bytes": 16312721408,
  "free_bytes": 44889079808,
  "gpu": "NVIDIA GeForce RTX 3050 Laptop GPU, 4096 MiB, 616.56",
  "python": "3.12.3",
  "node": "v26.15.1"
}
```

System defaults Python 3.14 and Node 24 were not used. Git Bash with local GNU Make. Times are UTC.

## 2026-12-19T20:03:10.036421+00:00

`python -m ml.training.train_fabric --benchmark` at `739834c34c63b0182fc6a3e7d5e5975c2258577e`

Starting `fabric-E1-seed0-benchmark` on NVIDIA GeForce RTX 3050 Laptop GPU from `yolo26s.pt`. Seed 0, epochs 1, batch 4, side 640, workers 2.

## 2026-12-19T20:03:10.036421+00:00

`python -m ml.training.train_fabric --benchmark` at `739834c34c63b0182fc6a3e7d5e5975c2258577e`

Completed `fabric-E1-seed0-benchmark` in 183.5 s. Validation mAP50-95 0.00699, mAP50 0.01234. [Full configuration](results/fabric-E1-seed0-benchmark/args.yaml).

## 2026-12-19T20:06:25.390014+00:00

`python -m ml.training.train_fabric --benchmark (budget review)` at `739834c34c63b0182fc6a3e7d5e5975c2258577e`

One cold epoch including model startup, disk cache and final validation took 183.5 s. A naive 150-fold projection is 7.64 h, overestimating recurring costs. Batch 4 used 1.34 GiB in the training log. With 4 GiB shared with the display, use batch 8 at side 640 and a smaller batch at side 960 to leave room for validation. The benchmark is excluded from selection.

## 2026-12-19T20:06:31.523434+00:00

`python -m ml.training.train_fabric --experiment E1 --batch 8` at `d85871c583cbde17570b43fd7eec093bbb1241ba`

Starting `fabric-E1-seed0` on NVIDIA GeForce RTX 3050 Laptop GPU from `yolo26s.pt`. Seed 0, epochs 150, batch 8, side 640, workers 2.

## 2026-12-19T20:35:46.164814+00:00

`python -m backend.tests.test_fabric_parity` at `ce602c90ae791e7b052e5060d91caa38c90f4e84`

Engineering check on the one-epoch benchmark only. Fabric: 30 valid images, 161 matched detections. This does not establish parity for the final checkpoint.

## 2026-12-19T20:06:31.523434+00:00

`python -m ml.training.train_fabric --experiment E1 --batch 8` at `d85871c583cbde17570b43fd7eec093bbb1241ba`

Completed `fabric-E1-seed0` in 5015.6 s. Validation mAP50-95 0.45875, mAP50 0.84843. [Full configuration](results/fabric-E1-seed0/args.yaml).

## 2026-12-19T21:30:13.621347+00:00

`python -m ml.training.train_fabric --experiment E2 --batch 8` at `510972b4dc38251f0a66c85bc448468ba8d0774b`

Starting `fabric-E2-seed0` on NVIDIA GeForce RTX 3050 Laptop GPU from `yolo26n.pt`. Seed 0, epochs 150, batch 8, side 640, workers 2.

## 2026-12-19T21:30:13.621347+00:00

`python -m ml.training.train_fabric --experiment E2 --batch 8` at `510972b4dc38251f0a66c85bc448468ba8d0774b`

Completed `fabric-E2-seed0` in 4052.5 s. Validation mAP50-95 0.45375, mAP50 0.84301. [Full configuration](results/fabric-E2-seed0/args.yaml).

## 2026-12-19T22:37:55.970354+00:00

`python -m ml.training.train_fabric --experiment E3 --batch 3` at `1f5f59480029c9f3f4df6a4ec56cd4d61b65087d`

Starting `fabric-E3-seed0` on NVIDIA GeForce RTX 3050 Laptop GPU from `yolo26s.pt`. Seed 0, epochs 150, batch 3, side 960, workers 2.

## 2026-12-19T22:37:55.970354+00:00

`python -m ml.training.train_fabric --experiment E3 --batch 3` at `1f5f59480029c9f3f4df6a4ec56cd4d61b65087d`

Completed `fabric-E3-seed0` in 8954.1 s. Validation mAP50-95 0.42320, mAP50 0.81764. [Full configuration](results/fabric-E3-seed0/args.yaml).

## 2026-12-20T01:07:15.879950+00:00

`python -m ml.training.train_fabric --freeze` at `091206cf355d11643a92de28b8c48bf2cc8b4839`

Frozen before test: `fabric-E1-seed0` by validation mAP50-95 then mAP50, seed zero. Checkpoint SHA-256 `84567654842afa7ea493a4a5cecac3fa40038b90fc268a73a1b5aa5804f625f0`.

## 2026-12-20T01:12:03.317924+00:00

`python -m ml.training.validate_fabric` at `091206cf355d11643a92de28b8c48bf2cc8b4839`

Frozen validation micro-F1 threshold 0.25, floor 0.1. IoU 0.5, class-aware, ties favor the higher threshold.

## 2026-12-20T01:42:35.464735+00:00

`bash scripts/evaluate_all.sh fabric` at `0f43cd31507933e84b086bfd8b16d8eeaaf9b805`

Frozen fabric test: mAP50 0.85542, mAP50-95 0.47054, F1 0.78466. Scoring and plotting 78.9 s. [Report](results/fabric_test_report.json).

## 2026-12-20T01:45:16.539277+00:00

`python -m ml.training.train_fabric --seed 1 --experiment E1 --batch 8 --epochs 150 --workers 2` at `29a2d65ca03ada1763b2161861449e6cd6928dd8`

Starting `fabric-E1-seed1` on NVIDIA GeForce RTX 3050 Laptop GPU from `yolo26s.pt`. Seed 1, epochs 150, batch 8, side 640, workers 2.

## 2026-12-20T01:45:12.323978+00:00

`python -m ml.training.resolution_probe` at `29a2d65ca03ada1763b2161861449e6cd6928dd8`

Validation resolution probe at common confidence 0.25. [Bucket and class recall](results/fabric_resolution_probe.json). Selection unchanged.

## 2026-12-20T15:10:40.236919+00:00

`python -m ml.training.train_stitch --batch 24 --workers 1` at `2aaa7cc1ebbd4a5050e3ef1bfc292a7bd1ac5ca2`

Starting stitch-b0-seed0 on NVIDIA GeForce RTX 3050 Laptop GPU, seed 0, batch 24. Frozen head then full network, selecting by held-out fabric validation macro-F1.

## 2026-12-20T15:12:07.274604+00:00

`python -m ml.training.repeat_fabric` at `2aaa7cc1ebbd4a5050e3ef1bfc292a7bd1ac5ca2`

Interruption noted at restart: the seed-one process stopped before completion, last completed epoch 48, trainer elapsed 1399.86 s. No repeat result reported. Prioritizing the primary classifier; frozen seed-zero choice unchanged.

## 2026-12-20T15:10:40.236919+00:00

`python -m ml.training.train_stitch --batch 24 --workers 1` at `2aaa7cc1ebbd4a5050e3ef1bfc292a7bd1ac5ca2`

Frozen before test: stitch-b0-seed0, epoch 23, validation macro-F1 0.42498, 2211.6 seconds, checkpoint `19f8e557e17425f3ac5b4e0f1921cfa92676644c1a2f2804b72285c95d7d43e9`.

## 2026-12-20T15:48:08.019644+00:00

`bash scripts/evaluate_all.sh stitch` at `a71391a26574c539c5b10fda81700accb3b978cf`

Frozen before classifier test: validation max-softmax 20th percentile 0.303773. Graph `1d2d683892f5b7daf4ac42b7700fe37cd8e671c38c573deb858e16dacc7dda94`. Classification scores include uncertain crops.

## 2026-12-20T15:49:58.940135+00:00

`bash scripts/evaluate_all.sh stitch` at `a71391a26574c539c5b10fda81700accb3b978cf`

Stitch test accuracy 0.29795, macro-F1 0.29924, binary AUROC 0.57680, ECE 0.45699. Export and scoring 244.3 s.

## 2026-12-20T16:05:05.415668+00:00

`python -m ml.training.train_fabric --seed 1 --experiment E1 --batch 8 --epochs 150 --workers 2 --suffix=-restart` at `155b5500a4168f0b98bb0aec9757581df5b09efb`

Starting `fabric-E1-seed1-restart` on NVIDIA GeForce RTX 3050 Laptop GPU from `yolo26s.pt`. Seed 1, epochs 150, batch 8, side 640, workers 2.

## 2026-12-20T16:05:05.415668+00:00

`python -m ml.training.train_fabric --seed 1 --experiment E1 --batch 8 --epochs 150 --workers 2 --suffix=-restart` at `155b5500a4168f0b98bb0aec9757581df5b09efb`

Completed `fabric-E1-seed1-restart` in 4613.3 s. Validation mAP50-95 0.44902, mAP50 0.84794. [Full configuration](results/fabric-E1-seed1-restart/args.yaml).

## 2026-12-20T17:22:08.331462+00:00

`python -m ml.training.train_fabric --seed 2 --experiment E1 --batch 8 --epochs 150 --workers 2` at `52c2de4a454cd2dbd69a8d3478f1b1d32c200f84`

Starting `fabric-E1-seed2` on NVIDIA GeForce RTX 3050 Laptop GPU from `yolo26s.pt`. Seed 2, epochs 150, batch 8, side 640, workers 2.

## 2026-12-20T17:35:12.415457+00:00

`python -m scripts.measure_memory` at `52c2de4a454cd2dbd69a8d3478f1b1d32c200f84`

Runtime RSS: fabric load +47.7 MiB, peak +225.8 MiB; stitch load +17.4 MiB, peak +43.2 MiB.

## 2026-12-20T17:42:56.482183+00:00

`python -m scripts.qualitative_predictions` at `52c2de4a454cd2dbd69a8d3478f1b1d32c200f84`

Recorded released-ONNX predictions and ground truth for committed sample images.

## 2026-12-24T14:05:30.995158+00:00

`python -m scripts.measure_memory --record` at `0b2bbd3a499ad0fed3e7c052c3842354ff02b471`

Runtime RSS: fabric load +47.2 MiB, peak +240.4 MiB; stitch load +24.4 MiB, peak +50.8 MiB.

## 2026-12-24T14:23:07.234909+00:00

`python -m scripts.qualitative_predictions --record` at `2627fe76d45210460fd2b375a667f2b610cbea2f` (run started 2026-12-24T14:23:01.240516+00:00)

Recorded released-ONNX predictions and ground truth for committed sample images.
