"""Process-local TeX and graphics environment. Never install into a user profile."""

import os
import shutil
import subprocess
from pathlib import Path

PAPER = Path(__file__).resolve().parents[1]
ROOT = PAPER.parent
CACHE = ROOT / ".cache"


def environment():
    home = CACHE / "tex-home"
    env = os.environ.copy()
    folders = {
        "HOME": home,
        "USERPROFILE": home,
        "APPDATA": home / "AppData/Roaming",
        "LOCALAPPDATA": home / "AppData/Local",
        "XDG_CONFIG_HOME": home / "config",
        "XDG_CACHE_HOME": home / "cache",
        "TECTONIC_CACHE_DIR": CACHE / "texcache",
        "TEMP": CACHE / "tmp",
        "TMP": CACHE / "tmp",
        "TMPDIR": CACHE / "tmp",
        "MPLCONFIGDIR": CACHE / "mpl",
    }
    for key, folder in folders.items():
        folder.mkdir(parents=True, exist_ok=True)
        env[key] = str(folder)
    env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1", PYTHONNOUSERSITE="1")
    return env


def sources():
    return [
        PAPER / "main.tex",
        PAPER / "references.bib",
        *sorted((PAPER / "sections").glob("*.tex")),
        *sorted((PAPER / "tables").glob("*.tex")),
        *sorted((PAPER / "figures").glob("fig*.pdf")),
    ]


def stage(directory):
    """No previous BBL, AUX, PDF or files outside the source package."""
    for src in sources():
        target = directory / src.relative_to(PAPER)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, target)


def compile_tex(directory, *, offline=False):
    binary = "tectonic.exe" if os.name == "nt" else "tectonic"
    program = Path(os.environ.get("TECTONIC") or CACHE / "tectonic" / binary).resolve()
    if not program.is_relative_to(ROOT) or not program.is_file():
        raise FileNotFoundError(f"Project-local Tectonic required: {program}")
    args = [str(program), "--untrusted", "--keep-logs", "--keep-intermediates"]
    if offline:
        args.append("--only-cached")
    env = environment()
    env["SOURCE_DATE_EPOCH"] = subprocess.check_output(
        ["git", "show", "-s", "--format=%ct", "results-freeze^{commit}"],
        cwd=ROOT,
        text=True,
    ).strip()
    result = subprocess.run(
        [*args, "main.tex"],
        cwd=directory,
        env=env,
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    (CACHE / "tectonic-build.log").write_text(result.stdout, encoding="utf-8")
    if result.returncode:
        raise RuntimeError(result.stdout[-2500:])
    return result.stdout
