"""Build the landing illustration solely from cached held-out ONNX output."""

from PIL import Image, ImageDraw, ImageFont, ImageOps

from ml.common import MODELS, ROOT, RUNS, provenance, read, register, save, sha


def generate():
    public = ROOT / "frontend/public"
    picture = public / "inspection.webp"
    data = ROOT / "frontend/src/headlines.json"
    if picture.exists() or data.exists():
        raise FileExistsError(
            "Landing example already published. Use scripts.check_numbers."
        )
    run = provenance("python -m scripts.landing")
    fabric = read(MODELS / "fabric_test_report.json")
    classifier = read(MODELS / "stitch_test_report.json")
    info = read(MODELS / "fabric_inference_config.json")
    photo = public / "samples/BDFD9_0658.jpg"
    cache = RUNS / fabric["run_id"] / "test_predictions"
    inputs = read(cache / "inputs.json")
    assert inputs["identity"]["onnx_sha256"] == fabric["onnx_sha256"]
    index = inputs["files"].index({"name": photo.name, "sha256": sha(photo)})
    record = read(cache / f"{index:05d}.json")
    assert record["filename"] == photo.name
    with Image.open(photo) as original:
        image = ImageOps.exif_transpose(original).convert("RGB")
    image.thumbnail((1100, 850))
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=26)
    for d in record["detections"]:
        if d["confidence"] < fabric["threshold"]:
            continue
        x, y, r, b = [
            p * s for p, s in zip(d["bbox_xyxy_norm"], image.size * 2, strict=True)
        ]
        color = info["colors"][d["class_id"]]
        draw.rectangle((x, y, r, b), outline=color, width=5)
        text = f"{d['class_name']}  {d['confidence']:.1%}"
        draw.rectangle(
            (x, y - 48, x + draw.textlength(text, font=font) + 32, y), fill=color
        )
        draw.text((x + 16, y - 38), text, font=font, fill="#071521")
    image.save(picture, quality=91)
    save(
        data,
        {
            **run,
            "map50": fabric["map50"],
            "map": fabric["map50_95"],
            "accuracy": classifier["accuracy"],
            "photo": photo.name,
            "graph": fabric["onnx_sha256"][:12],
        },
    )
    register(run, [picture, data])


if __name__ == "__main__":
    generate()
