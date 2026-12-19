"""Execute the audit and results readers against the committed artifact schema."""

import argparse
import json
import os
import sys

import nbformat as nb
from nbclient import NotebookClient

from ml.common import ROOT, provenance, register


def render(name, title, reports, plots):
    output = ROOT / f"notebooks/{name}.ipynb"
    notebook = nb.v4.new_notebook()
    notebook.cells = [
        nb.v4.new_markdown_cell(
            f"# {title}\n\nRun from the project environment. Reads saved artifacts only; does not run test inference."
        ),
        nb.v4.new_code_cell(
            "from pathlib import Path\nimport json\nfrom IPython.display import Image, display\n"
            "base = Path('docs/results') if Path('docs').exists() else Path('../docs/results')"
        ),
    ]
    for report in reports:
        notebook.cells.append(
            nb.v4.new_code_cell(f"json.loads((base / '{report}.json').read_text())")
        )
    for plot in plots:
        notebook.cells.append(
            nb.v4.new_code_cell(
                f"display(Image(filename=str(base / '{plot}.png'), width=850))"
            )
        )
    # Ensure the kernel uses this checkout's interpreter, not a user kernelspec.
    kernel_dir = ROOT / ".cache/jupyter/kernels/texscan"
    kernel_dir.mkdir(parents=True, exist_ok=True)
    (kernel_dir / "kernel.json").write_text(
        json.dumps(
            {
                "argv": [
                    sys.executable,
                    "-m",
                    "ipykernel_launcher",
                    "-f",
                    "{connection_file}",
                ],
                "display_name": "TexScan",
                "language": "python",
            }
        )
    )
    os.environ["JUPYTER_PATH"] = str(kernel_dir.parents[1])
    os.environ["IPYTHONDIR"] = str(ROOT / ".cache/ipython")
    NotebookClient(notebook, kernel_name="texscan", timeout=120).execute(cwd=str(ROOT))
    nb.write(notebook, output)
    register(provenance(f"python -m scripts.notebooks {sys.argv[1]}"), [output])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("kind", choices=["audit", "results"])
    if parser.parse_args().kind == "audit":
        render(
            "01_data_audit",
            "BDFD9: official split and provenance",
            ["fabric_audit"],
            ["fabric_distributions", "fabric_labels"],
        )
    else:
        render(
            "02_results_walkthrough",
            "Frozen test evaluation",
            ["fabric_test_report", "stitch_test_report"],
            [
                "fabric_training_curves",
                "fabric_per_class_ap",
                "fabric_confusion_matrix",
                "fabric_failure_cases",
                "stitch_training_curves",
                "stitch_per_class_f1",
                "stitch_confusion_matrix",
                "stitch_roc",
            ],
        )
