# scripts/

Host-side utilities. They run on the PC — Windows for anything that touches USB
(capture, flash, live plot), WSL for the training pipeline. None of them run on
the ESP32.

New machine? Start with `python scripts/check_env.py`.
In a hurry? `bash scripts/run_pipeline.sh` does the whole training pipeline.

## Pipeline

| Script | What it does |
|---|---|
| `check_env.py` | Doctor: Python version, required packages, `onnx2tf` on PATH, data + artefacts, one verdict |
| `run_pipeline.sh` / `run_pipeline.ps1` | Activates the venv, sets `MHE_RAW_DIR`, runs the five steps and stops on the first failure |
| `export_v3_tflite.py` | PyTorch → ONNX → float TFLite → INT8 TFLite, with parity and accuracy checks at every hop |
| `generate_model_header.py` | `v3_int8.tflite` → `src/inference/include/model_data.h` |
| `generate_norm_params.py` | `train_mean/std.npy` → `src/inference/include/norm_params.h` |

Steps 1–2 of the pipeline are `src/training/preprocess.py` and
`src/training/train.py` (they live with the model code, not here).

## Data

| Script | What it does |
|---|---|
| `collect_csv.py` | Records a fixed 20-second raw capture from the board (needs the collection firmware, 921600 baud) |
| `check_jga25_data.py` | Per-file rpm / current / vibration stats — sanity check the captures before training |
| `fix_rpm_units.py` | One-time correction of captures logged before Phase 15a (330 → 3102 counts/rev). Idempotent, keeps a backup |
| `make_fixtures.py` | Regenerates the tiny CSVs in `tests/fixtures/` that CI uses |

## Bench / live

| Script | What it does |
|---|---|
| `plot_live.py` | Live matplotlib monitor: vibration, current, speed, class probabilities (needs the inference firmware, 115200 baud) |
| `measure_inference_time.py` | Captures `# INVOKE_US` lines and reports median / p95 on-device inference time |

## Model checks

| Script | What it does |
|---|---|
| `eval_checkpoint.py` | Accuracy, per-class accuracy and confusion matrix of any checkpoint on the current test set |

```bash
# example: compare the deployed model with the old TT one
python scripts/eval_checkpoint.py models/checkpoints/v3_5ch_flat_jga25.pt
```

## Retired (moved to `archive/scripts_legacy/`)

`log_data.py`, `quantize_v3_int8.py`, `check_int8_sanity.py`,
`test_tflite_alive.py`, `verify_v3_float_accuracy.py`, `test_real_data.py` and
`test_param.py` were one-off experiments from the 6-channel / TT era, or were
superseded by `export_v3_tflite.py`. They are kept for reference only — several
of them point at files that no longer exist (`v3_motor_health_int8.tflite`,
`v3_6ch_flat.pt` with 6 input channels).
