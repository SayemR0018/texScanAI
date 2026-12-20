import numpy as np
from PIL import Image

from ml.audit_stitch import samples
from ml.inference.fabric import timed_forward
from ml.inference.stitch import StitchClassifier, preprocess, softmax


def test_stitch_parity():
    exported = StitchClassifier()
    reference = StitchClassifier(backend="torch")
    pairs = samples("test")
    for i in np.random.default_rng(0).choice(len(pairs), 30, replace=False):
        path, _ = pairs[i]
        with Image.open(path) as image:
            batch, _ = preprocess(image, exported.info["training"])
        scores, _ = timed_forward(exported.session, batch)
        pytorch = softmax(reference.forward(batch))
        onnx = softmax(scores)
        assert int(pytorch.argmax()) == int(onnx.argmax())
        np.testing.assert_allclose(onnx, pytorch, rtol=1e-4, atol=1e-5)
