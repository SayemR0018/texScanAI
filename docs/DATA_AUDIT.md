# BDFD9 v3 audit

Official split retained. Every image decoded and checked against metadata. Only author-marked backgrounds may have empty labels. Class IDs, YOLO coordinates, dimensions, instance counts, class membership, SHA-256, equal pHash and provenance groups checked. Small Hamming distances are review candidates, not proof of duplication. Tiny means under 0.1% of frame area. Original labels were not clipped or rewritten.

![Distributions](results/fabric_distributions.png)

![Training examples](results/fabric_labels.png)

Nath et al., [BDFD9 v3](https://doi.org/10.17632/z49cc7zvfc.3), CC BY 4.0, resized with boxes.

```json
{
  "command": "python -m ml.audit_fabric",
  "commit": "a5f997be528fb29d20006a954313dd359f3ce977",
  "utc": "2026-12-19T19:59:48.881024+00:00",
  "source": {
    "record": [
      "z49cc7zvfc",
      3
    ],
    "archive_sha256": "e8f97873113b46cae7ec92c7b7aeda37456596d4af8b5a4cf6c06c45bf39ee46",
    "file_sha256": "fe07759078d138b87d0f7fd5511476f4efc4f985095741daa60f83af9139a539"
  },
  "names": [
    "DropStitch",
    "Hole",
    "Horizontal LineMark",
    "Knot",
    "Oil Spot",
    "Setup",
    "Slub",
    "Vertical LineMark",
    "Yarn Dust"
  ],
  "split": {
    "train": 726,
    "valid": 220,
    "test": 142
  },
  "instances": 1388,
  "images_by_class": {
    "train": {
      "Horizontal LineMark": 55,
      "Slub": 81,
      "Vertical LineMark": 125,
      "Hole": 83,
      "DropStitch": 80,
      "Knot": 76,
      "Yarn Dust": 132,
      "Oil Spot": 54,
      "Setup": 69
    },
    "valid": {
      "DropStitch": 22,
      "Horizontal LineMark": 23,
      "Hole": 23,
      "Vertical LineMark": 34,
      "Slub": 22,
      "Knot": 22,
      "Yarn Dust": 37,
      "Oil Spot": 18,
      "Setup": 24
    },
    "test": {
      "Hole": 15,
      "Horizontal LineMark": 15,
      "Vertical LineMark": 20,
      "DropStitch": 14,
      "Slub": 15,
      "Knot": 15,
      "Yarn Dust": 24,
      "Oil Spot": 14,
      "Setup": 15
    }
  },
  "instances_by_class": {
    "train": {
      "Horizontal LineMark": 57,
      "Slub": 81,
      "Vertical LineMark": 207,
      "Hole": 84,
      "DropStitch": 88,
      "Knot": 77,
      "Yarn Dust": 162,
      "Oil Spot": 110,
      "Setup": 89
    },
    "valid": {
      "DropStitch": 25,
      "Horizontal LineMark": 23,
      "Hole": 23,
      "Vertical LineMark": 59,
      "Slub": 22,
      "Knot": 22,
      "Yarn Dust": 41,
      "Oil Spot": 30,
      "Setup": 26
    },
    "test": {
      "Hole": 15,
      "Horizontal LineMark": 15,
      "Vertical LineMark": 33,
      "DropStitch": 14,
      "Slub": 15,
      "Knot": 15,
      "Yarn Dust": 26,
      "Oil Spot": 14,
      "Setup": 15
    }
  },
  "factory": {
    "train": {
      "F4": 394,
      "F1": 87,
      "F2": 174,
      "F3": 71
    },
    "valid": {
      "F4": 119,
      "F1": 25,
      "F2": 52,
      "F3": 24
    },
    "test": {
      "F4": 74,
      "F1": 17,
      "F2": 36,
      "F3": 15
    }
  },
  "device": {
    "train": {
      "Apple iPhone 14 Pro Max": 394,
      "Google Pixel 6": 332
    },
    "valid": {
      "Apple iPhone 14 Pro Max": 119,
      "Google Pixel 6": 101
    },
    "test": {
      "Apple iPhone 14 Pro Max": 74,
      "Google Pixel 6": 68
    }
  },
  "background": [
    "BDFD9_0051.webp",
    "BDFD9_1011.jpg"
  ],
  "out_of_frame": [],
  "megapixels": {
    "min": 0.084835,
    "p10": 1.572516,
    "median": 1.572528,
    "p90": 1.573352,
    "max": 12.192768
  },
  "relative_area": {
    "min": 8.784299999999999e-07,
    "p10": 0.0023919694404,
    "median": 0.023848280893500003,
    "p90": 0.10302382891199997,
    "max": 0.442950209856
  },
  "tiny_below_0.001": 69,
  "groups": 1014,
  "cross_split_sha256": 0,
  "cross_split_groups": 0,
  "cross_split_phash_distance_le_4": [
    [
      2,
      "BDFD9_0684.jpg",
      "BDFD9_0705.jpg"
    ],
    [
      4,
      "BDFD9_0680.jpg",
      "BDFD9_0705.jpg"
    ],
    [
      4,
      "BDFD9_0680.jpg",
      "BDFD9_0979.jpg"
    ],
    [
      4,
      "BDFD9_0680.jpg",
      "BDFD9_0997.jpg"
    ],
    [
      4,
      "BDFD9_0683.jpg",
      "BDFD9_0674.jpg"
    ],
    [
      4,
      "BDFD9_0689.jpg",
      "BDFD9_0702.jpg"
    ],
    [
      4,
      "BDFD9_0705.jpg",
      "BDFD9_0678.jpg"
    ]
  ],
  "matches_record": true
}
```
