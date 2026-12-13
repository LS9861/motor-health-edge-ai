#!/usr/bin/env python3
"""Environment doctor for motor-health-edge-ai.

Run this first on any new machine:

    python scripts/check_env.py

It checks the interpreter, the packages the pipeline imports, the external
``onnx2tf`` command, the capture data and the generated artefacts, then prints a
verdict.  Exit code 0 means "ready to run the pipeline".

Nothing here trains or writes anything - it is a read-only inspection.
"""
from __future__ import annotations

import importlib
import platform
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# (import name, what needs it, (minimum major, minor))
REQUIRED = [
    ("numpy", "preprocess / windowing", (1, 26)),
    ("pandas", "preprocess / capture checks", (2, 2)),
    ("yaml", "configs/sensors.yaml", (6, 0)),
    ("sklearn", "train.py metrics", (1, 5)),
    ("torch", "train.py", (2, 5)),
    ("tensorflow", "export + INT8 quantisation", (2, 19)),
    ("onnx", "PyTorch -> ONNX", (1, 16)),
    ("onnxruntime", "ONNX parity check", (1, 17)),
    ("onnx2tf", "ONNX -> TFLite", (1, 28)),
]

OPTIONAL = [
    ("serial", "collect_csv.py (capture machine only)"),
    ("matplotlib", "figures + plot_live.py"),
    ("reportlab", "ML_info PDFs"),
    ("pytest", "tests/"),
    ("scipy", "numeric stack"),
]

DATA = [
    ("data/raw/jga25", "JGA25 capture CSVs"),
    ("data/processed/X_train.npy", "preprocessed windows"),
    ("models/checkpoints/v3_5ch_flat_jga25.pt", "trained weights"),
    ("models/tflite/v3_int8.tflite", "INT8 model"),
    ("src/inference/include/model_data.h", "firmware model header"),
    ("src/inference/include/norm_params.h", "firmware normalisers"),
]

OK, BAD, WARN = "[ ok ]", "[FAIL]", "[warn]"


def version_tuple(mod) -> tuple[int, ...]:
    raw = str(getattr(mod, "__version__", "0"))
    parts = []
    for chunk in raw.replace("-", ".").split("."):
        digits = "".join(c for c in chunk if c.isdigit())
        if not digits:
            break
        parts.append(int(digits))
        if len(parts) == 3:
            break
    return tuple(parts) or (0,)


def check_packages(rows, required: bool) -> list[str]:
    problems = []
    for name, why, *rest in rows:
        minimum = rest[0] if rest else None
        try:
            mod = importlib.import_module(name)
        except Exception as exc:  # noqa: BLE001 - report any import failure
            tag = BAD if required else WARN
            print(f"  {tag}  {name:14s} {'missing':14s} {why}  ({type(exc).__name__})")
            if required:
                problems.append(name)
            continue
        ver = version_tuple(mod)
        note = ""
        if minimum and ver < tuple(minimum):
            note = f"  <-- older than {'.'.join(map(str, minimum))}"
            if required:
                problems.append(name)
        print(f"  {OK}  {name:14s} {str(getattr(mod, '__version__', '?')):14s} {why}{note}")
    return problems


def main() -> int:
    print("motor-health-edge-ai - environment check")
    print(f"  platform : {platform.system()} {platform.release()}")
    print(f"  python   : {sys.version.split()[0]}  ({sys.executable})")
    print(f"  repo     : {REPO_ROOT}")

    on_windows = platform.system() == "Windows"
    py_ver = sys.version_info[:2]
    if py_ver != (3, 12):
        hint = "the pinned stack targets Python 3.12"
        if py_ver >= (3, 14):
            hint = "tensorflow 2.19 has no wheels for this Python; use 3.12"
        print(f"  {WARN}  python {py_ver[0]}.{py_ver[1]} - {hint}")

    print("\nREQUIRED PACKAGES")
    missing = check_packages(REQUIRED, required=True)

    print("\nOPTIONAL PACKAGES")
    check_packages(OPTIONAL, required=False)

    print("\nEXTERNAL COMMANDS")
    for cmd in ("onnx2tf", "pio", "esptool"):
        found = shutil.which(cmd)
        if found:
            print(f"  {OK}  {cmd:14s} {found}")
        elif cmd == "onnx2tf" and "onnx2tf" not in missing:
            print(f"  {WARN}  {cmd:14s} module imports but not on PATH "
                  f"(activate the venv before exporting)")
        else:
            print(f"  {WARN}  {cmd:14s} not found")

    print("\nDATA + ARTEFACTS")
    for rel, why in DATA:
        path = REPO_ROOT / rel
        if path.exists():
            count = ""
            if path.is_dir():
                count = f" ({len(list(path.glob('*.csv')))} csv)"
            print(f"  {OK}  {rel}{count}")
        else:
            print(f"  {BAD}  {rel}  - {why} missing")
            missing.append(rel)

    print()
    if not missing:
        print("RESULT: ready - the training/export pipeline can run here.")
        return 0

    print(f"RESULT: {len(missing)} problem(s) - the pipeline cannot run in this interpreter.")
    if on_windows and "tensorflow" in missing:
        print("Hints:")
        print("  * This is Windows Python without the ML stack.")
        print("  * Use the project WSL venv (already set up), or install Python 3.12")
        print("    and create .venv from requirements.txt.")
        print("  * Step-by-step: docs/environment_setup.md")
    else:
        print("Hints:")
        print("  * Activate the virtualenv first (so onnx2tf is on PATH).")
        print("  * Install the stack: pip install -r requirements.txt")
        print("  * Step-by-step: docs/environment_setup.md")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
