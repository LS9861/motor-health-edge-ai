# scripts/quantize_v3_int8.py
#
# Step 4 — Quantize the verified float TFLite (v3_float.tflite) to INT8.
#
# THE FIX: the representative dataset must be NORMALIZED (subtract mean,
# divide by std) before it is fed to the quantizer. Passing raw sensor
# values (current ≈ 185 mA, voltage ≈ 6 V) forces the quantizer to
# choose an input scale big enough to fit those magnitudes, which then
# squashes the model's real input range [-3, +3] to a single int8 value.

import numpy as np
import tensorflow as tf
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FLOAT = REPO / "models" / "tflite" / "v3_float.tflite"
INT8  = REPO / "models" / "tflite" / "v3_motor_health_int8.tflite"
XTR   = REPO / "data" / "processed" / "X_train.npy"
MNP   = REPO / "data" / "processed" / "train_mean.npy"
SDP   = REPO / "data" / "processed" / "train_std.npy"

# ---- Load representative data and normalization stats ----
X_train = np.load(XTR).astype(np.float32)          # (635, 50, 6)
mean    = np.load(MNP).astype(np.float32)          # (6,)
std     = np.load(SDP).astype(np.float32)          # (6,)
std[std == 0] = 1.0

# ---- Normalize EXACTLY the way training did ----
X_norm = (X_train - mean) / std

print("Sanity check (should both be ≈ 1.0):")
print("  raw   current std =", X_train[:,:,3].std().round(3))
print("  norm  current std =", X_norm [:, :,3].std().round(3))

# ---- Build representative dataset (200 windows, C-major layout) ----
N = min(200, len(X_norm))
idx = np.random.RandomState(42).choice(len(X_norm), N, replace=False)

def representative_dataset():
    for i in idx:
        # X_norm[i] is (50, 6) in (T, C). TFLite wants (1, 6, 50) in (C, T).
        yield [X_norm[i].T[np.newaxis, :, :].astype(np.float32)]

# ---- Load float model, convert, quantize ----
interp = tf.lite.Interpreter(model_path=str(FLOAT))
interp.allocate_tensors()

converter = tf.lite.TFLiteConverter.from_interpreter(interp)
converter.optimizations = [tf.lite.Optimize.DEFAULT]
converter.representative_dataset = representative_dataset
converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
converter.inference_input_type  = tf.int8
converter.inference_output_type = tf.int8

int8_bytes = converter.convert()
INT8.write_bytes(int8_bytes)

print(f"\nSaved: {INT8}  ({INT8.stat().st_size / 1024:.1f} KB)")