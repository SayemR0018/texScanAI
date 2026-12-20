"""Training-only reference backends. Never imported by the ONNX serving path."""

import torch
from ultralytics import YOLO

from ml.common import sha
from ml.training.train_stitch import build


def stitch_model(path, run):
    if sha(path) != run["checkpoint_sha256"]:
        raise ValueError("Stitch checkpoint digest mismatch")
    torch.set_num_threads(1)
    net = build(len(run["class_weights"]))
    net.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
    return net.eval()


def stitch_forward(path, run):
    net = stitch_model(path, run)

    @torch.inference_mode()
    def forward(batch):
        return net(torch.from_numpy(batch)).numpy()

    return forward


def fabric_forward(path, max_det):
    torch.set_num_threads(1)
    model = YOLO(str(path)).model.float().cpu().eval()
    model.end2end = True
    model.model[-1].max_det = max_det
    if not model.end2end:
        raise ValueError("Checkpoint does not have an NMS-free detection head")

    @torch.inference_mode()
    def forward(batch):
        output = model(torch.from_numpy(batch))
        if isinstance(output, tuple):
            output = output[0]
        return output.numpy()

    return forward
