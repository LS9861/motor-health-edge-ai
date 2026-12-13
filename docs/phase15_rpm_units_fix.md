# Phase 15a — Speed units: the dashboard said 300 rpm, the motor was doing 30

> **One-line summary.** One encoder constant (`330` counts/rev) was derived from
> the motor's *rated output speed* (30 rpm) instead of its *gear ratio* (~1:282).
> Every speed the system reported was **9.4x too high**. The classifier was never
> wrong — a standardised feature is invariant to a constant scale — but the
> number on the dashboard, in the serial log, in the docs and in the demo video
> all were.

## Symptom

A JGA25-370 rated **30 rpm at 12 V** showed **255–305 rpm** on the dashboard and
in the serial log, while a hand count of the output shaft gave ~30 rpm.

## Root cause

```cpp
// v1 firmware
constexpr int HOLES_PER_REV = 330;   // "11 PPR x 30 gear"
```

The JGA25-370's magnetic encoder sits on the **motor shaft, before the gearbox**
and emits **11 pulses per motor revolution** on channel A. This unit's gearbox is
~**1:282** (the 12 V / 27 rpm variant), so one revolution of the *output* shaft
is `11 x 282 = 3102` encoder counts — not 330.

The `30` in the comment was the motor's rated **output speed**, not its gear
ratio. Reported speed scales as `1/CPR`, so the firmware over-reported by
`3102 / 330 = 9.4x`: a motor turning at 32 rpm was displayed as 303.

## How it was confirmed

| Evidence | Result |
|---|---|
| Pulse rate at 14 V | ~1,670 pulses/s → 1,670/11 × 60 = **9,100 motor rpm** |
| Same pulses, 1:282 gearbox | 9,100 / 282 = **32.3 rpm at the shaft** |
| Firmware display | **303.6** (9.4x too high) |
| Physical shaft count | **~30 rpm** |
| Datasheet line for this variant | **27 rpm at 12 V** |
| After correction | 12 V: 27.1 · 13 V: 30.0 · 14 V: 32.3 rpm |

## Why the model was never wrong

RPM is the 5th input channel. The training CSVs and the inference path used the
*same* 330 constant, so the feature was internally consistent — and after
per-channel standardisation a constant rescale of a channel is invisible:

    (k·x − k·mean) / (k·std)  ==  (x − mean) / std

Measured on the shipped checkpoint and test set:

| Experiment | Accuracy |
|---|---|
| Baseline `v3_5ch_flat_jga25` | **100%** (117/117) |
| RPM channel neutralised | 100% |
| RPM channel replaced by N(0,1) noise | 96.6% |
| **RPM / 9.4 with the OLD normaliser** (firmware-only fix) | **33.3%** |
| RPM / 9.4 with the corrected normaliser | **100%** |
| INT8 model on corrected units | **100%** |
| Max shift in normalised rpm, old vs new units | 0.004 σ (≈0.03 INT8 step) |

The fourth row is the trap: changing the firmware constant *alone* feeds the
model ≈ −10 σ on the RPM channel and collapses every prediction to *imbalanced* —
the same failure mode as the Phase 6 voltage shortcut, but this time caused by
the fix itself. Data, normaliser and firmware have to move together.

## What changed

| File | Change |
|---|---|
| `src/inference/src/main.cpp` | `ENCODER_PPR = 11`, `GEAR_RATIO = 282`, `ENCODER_CPR = 3102`; RPM printed with 1 decimal; standby gate 10 → 3 rpm |
| `src/inference/src/main.cpp` | removed the supply-voltage scaling of RPM at inference — the training data never had it, so it was a train/serve mismatch |
| `src/inference/src/collect_raw.cpp.Disabled` | `ENCODER_CPR = 11 × 282` |
| `scripts/fix_rpm_units.py` | **new** — rescales existing captures by 330/3102, with a backup |
| `data/raw/jga25/*.csv` | rpm column corrected (originals in `data/raw/jga25_rpm330_backup/`) |
| `data/processed/*.npy` | regenerated — `NORM_MEAN[rpm]` 270.588 → 28.792, `NORM_STD` 23.991 → 2.552 |
| `src/inference/include/norm_params.h` | regenerated |
| `configs/sensors.yaml` | new `encoder:` block (ppr 11, gear_ratio 282, cpr 3102) |
| `mqtt/flows.json`, `docs/*` | RPM gauge 0–400 → 0–40, every quoted speed corrected |

The PyTorch checkpoint and the INT8 `.tflite` are **unchanged** by this fix: the
unit change is absorbed by the RPM normaliser, so there is no new model to
re-validate on hardware. Re-training on the corrected data still converges to
100% (117/117), which is now what the README's reproduction steps do.

## Reproducing the correction

```bash
python scripts/fix_rpm_units.py            # 330 -> 3102, keeps a backup
MHE_RAW_DIR=data/raw/jga25 python src/training/preprocess.py
python scripts/generate_norm_params.py     # -> norm_params.h
python scripts/generate_model_header.py    # -> model_data.h (unchanged bytes)
```

## Lesson

A sensor constant is a *feature*, and a wrong one is silent: the same constant
produced the training data and the inference input, so accuracy, confusion matrix
and quantisation all looked perfect. The bug only surfaced where a number becomes
a **physical claim** — the dashboard, the log, the documentation, the demo video.

**Practical rule:** give every sensor a units test, not just an accuracy test.
Mark the shaft, run the motor for 10 s and count the turns (5 turns = ~30 rpm,
50 turns = ~300 rpm). That is a 30-second test that catches a 10x error, and no
amount of validation accuracy ever will.
