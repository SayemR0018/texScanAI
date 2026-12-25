"""Produce local inspection sheets from the actual PDF output, never mock-ups."""

import argparse
import math
from pathlib import Path

import pymupdf
from PIL import Image

PAPER = Path(__file__).resolve().parents[1]
OUT = PAPER.parent / ".cache" / "paper-review"


def sheets(figures=False):
    OUT.mkdir(parents=True, exist_ok=True)
    files = (
        sorted((PAPER / "figures").glob("fig*.pdf"))
        if figures
        else [PAPER / "main.pdf"]
    )
    pages = []
    for path in files:
        with pymupdf.open(path) as doc:
            for page in doc:
                scale = min(3, 875 / page.rect.width)
                pixmap = page.get_pixmap(
                    matrix=pymupdf.Matrix(scale, scale), alpha=False
                )
                im = Image.frombytes(
                    "RGB", (pixmap.width, pixmap.height), pixmap.samples
                )
                pages.append(im)
    group = 6 if figures else 2
    for start in range(0, len(pages), group):
        batch = pages[start : start + group]
        w, h = max(im.width for im in batch) + 16, max(im.height for im in batch) + 16
        sheet = Image.new(
            "RGB", (w * min(len(batch), 2), math.ceil(len(batch) / 2) * h), "#d7dbdf"
        )
        for i, im in enumerate(batch):
            sheet.paste(
                im,
                (
                    w * (i % 2) + (w - im.width) // 2,
                    h * (i // 2) + (h - im.height) // 2,
                ),
            )
        path = OUT / f"{'figures' if figures else 'pages'}-{start + 1}.png"
        sheet.save(path)
        print(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--figures", action="store_true")
    sheets(parser.parse_args().figures)
