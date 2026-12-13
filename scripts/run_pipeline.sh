#!/usr/bin/env bash
# One-command pipeline: preprocess -> train -> export -> headers.
#
#   bash scripts/run_pipeline.sh
#
# Works on Linux/WSL. Activates the project virtualenv if one is present, points
# preprocess.py at the JGA25 captures, and stops at the first failing step.
set -euo pipefail

cd "$(dirname "$0")/.."

for candidate in venv_py312 .venv venv; do
    if [ -f "$candidate/bin/activate" ]; then
        # shellcheck disable=SC1090,SC1091
        source "$candidate/bin/activate"
        echo "== venv: $candidate (python $(python -V 2>&1 | cut -d' ' -f2))"
        break
    fi
done

export MHE_RAW_DIR="${MHE_RAW_DIR:-data/raw/jga25}"
export PYTHONIOENCODING=utf-8
echo "== MHE_RAW_DIR=$MHE_RAW_DIR"

python scripts/check_env.py

echo ""
echo "== [1/5] preprocess"
python src/training/preprocess.py

echo ""
echo "== [2/5] train"
python src/training/train.py

echo ""
echo "== [3/5] export float + INT8 tflite"
python scripts/export_v3_tflite.py

echo ""
echo "== [4/5] model_data.h"
python scripts/generate_model_header.py

echo ""
echo "== [5/5] norm_params.h"
python scripts/generate_norm_params.py

echo ""
echo "== done. Flash with: cd src/inference && pio run -t upload"
