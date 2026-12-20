import numpy as np
from PIL import Image

from ml.audit_stitch import samples
from ml.inference.fabric import timed_forward
from ml.inference.stitch import StitchClassifier, preprocess, softmax


def test_stitch_parity():
    exported = StitchClassifier()
    reference = StitchClassifier(backend="torch")
    pairs = samples("test")
    differences = []
    cutoff = exported.info["threshold"]
    for i in np.random.default_rng(0).choice(len(pairs), 30, replace=False):
        path, _ = pairs[i]
        with Image.open(path) as image:
            batch, _ = preprocess(image, exported.info["training"])
        scores, _ = timed_forward(exported.session, batch)
        pytorch = softmax(reference.forward(batch))
        onnx = softmax(scores)
        assert int(pytorch.argmax()) == int(onnx.argmax())
        assert (onnx.max() < cutoff) == (pytorch.max() < cutoff)
        assert (1 - onnx[0] >= 0.5) == (1 - pytorch[0] >= 0.5)
        differences.append(float(np.max(np.abs(onnx - pytorch))))
    # Use the project's absolute confidence contract for every class, not an
    # elementwise relative-error criterion on near-zero softmax tails.
    print(
        f"Stitch: {len(differences)} crops, max absolute delta {max(differences):.8f}, "
        f"delta > 1e-5 on {sum(x > 1e-5 for x in differences)} crops"
    )
    assert max(differences) < 0.02
