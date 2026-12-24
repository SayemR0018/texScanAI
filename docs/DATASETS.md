# Data sources and permitted use

## Fabric surface localization

Prious Chandra Nath, Farhin Zahra, Aminul Islam, MD. Meraz Ahasan Shah,
M. Saef Ullah Miah and M. Mostafizur Rahman (2026), *BDFD9: An annotated
image dataset of nine fabric defect types collected in Bangladeshi textile
and garment factories*. Mendeley Data, V3.
[DOI: 10.17632/z49cc7zvfc.3](https://doi.org/10.17632/z49cc7zvfc.3).
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

The [inventory](DATA_AUDIT.md) reports actual counts from the verified
archive, not sums of the metadata's original box and polygon columns. The
authors supply a detection rectangle for every instance under `labels/`
and a separate segmentation tree. Only the detection tree is used. No label
remapping from earlier versions. Original sample files remain unchanged;
figures and preview thumbnails resize the photos and may overlay labels.

The authors photographed production fabric on phones under ambient lighting.
Images are re-encoded transfers rather than raw camera files. Session, factory,
fabric and device covary. Many knot images have very similar backgrounds;
see [manual duplicate review](DUPLICATE_REVIEW.md). Factory-level holdout
would remove entire classes from training. The official test therefore
measures within-collection performance, not generalization to new factories.
The authors report disagreement on Hole versus DropStitch and weaker
localization agreement for small defects. These are annotation caveats,
not measurements of this model.

## Sewing-stitch classification

Woo-Kyun Jung and Hyungjung Kim (2025), *StitchingNet*. Mendeley Data, V1.
[DOI: 10.17632/6tdthsjgfc.1](https://doi.org/10.17632/6tdthsjgfc.1).
[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
Non-commercial coursework only; the repository's software licence does
not relax the terms on the photographs. Do not infer commercial clearance
for a trained system from use in a university demonstration.

Related work: Jung, Kang, Kwon and Kim, *StitchingNet and deep transfer
learning method for sewing stitch defect detection*, Journal of Computational
Design and Engineering (2025), [doi:10.1093/jcde/qwaf037](https://doi.org/10.1093/jcde/qwaf037).
The [folder audit](DATA_AUDIT_stitching.md) found one thread suffix per
fabric code. The available metadata does not establish the camera or
machine inventory. The frame index is not a reliable sequence identifier;
a random frame split could share similar captures across partitions.
These labels do not localize defects on assembled garments.

## Acquisition

`scripts/download_data.py` follows the public Mendeley **Download All**
redirect for each specific version. It refreshes expiring redirects and
resumes by byte range keyed by the object ETag. It hashes both downloads,
checks the nested BDFD9 archive against Mendeley's file SHA-256 and records
source digests in each dataset's `.source.json`. The StitchingNet archive
digest is a local fingerprint, not an independent publisher signature.
No Kaggle credentials are necessary for the Mendeley download.

The following commands are for an approved, **separate** study with empty
outputs. The audit and notebook generators write evidence and provenance.
On the prepared release checkout, use
`& '.\.venv\Scripts\python.exe' -B -m scripts.verify_inputs --only data`
to check the retained archives and extracted files without rewriting them.

```bash
source scripts/env.sh
python scripts/download_data.py bdfd9 --workers 10
python -m ml.audit_fabric
python -m scripts.notebooks audit
python scripts/download_data.py stitchingnet --workers 8
```

If the public endpoint refuses downloads, use `--zip-path` with the official
archive inside `ml/datasets/raw/`. The BDFD9 importer accepts either the inner
v3 zip or the outer Download All zip. Raw datasets, per-image caches and
checkpoints are not part of the source distribution.

## Alternatives excluded from training

| Candidate | Reason |
|---|---|
| MVTec AD | Industrial anomaly benchmark without a matching garment task; CC BY-NC-SA terms. |
| NEU-DET, GC10-DET | Steel defects, not textiles. Unclear NEU-DET licensing and inconsistent GC10-DET inventory reports add uncertainty. |
| DAGM | Synthetic textures, not factory photographs. |
| Tianchi fabric, RAW-FABRID | Availability or licensing not established for this project; RAW-FABRID is grayscale lab imagery. |
| IEEE DataPort FabricDefect, United International University garment data | No downloadable files identified for the former in the supplied survey; author-mediated access for the latter. |
| Roboflow Universe garment sets | Account and provenance concerns. Revisit for buttons or seam localization only after checking rights and labels. |
| AITEX AFID | Lab strips with different acquisition and labels. Possible future defect-free false-alarm probe only. Do not assume mirror licensing applies to the original. |

For AFID see Silvestre-Blanes et al., *AUTEX Research Journal* (2019),
[doi:10.2478/aut-2019-0035](https://doi.org/10.2478/aut-2019-0035).
The exclusions describe project suitability and the supplied research survey,
not new audits of every third-party record.
