"""Training-only reference backends. Never imported by the ONNX serving path."""

import torch
from ultralytics import YOLO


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
