#!/usr/bin/env python3
"""Test if v3_6ch_flat.pt predicts correctly on REAL training data."""

import sys
import numpy as np
import torch
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src" / "training"))
from model import MotorCNN1D

# Load model
model = MotorCNN1D(in_channels=6, n_classes=3)
model.load_state_dict(torch.load(REPO_ROOT / "models" / "checkpoints" / "v3_6ch_flat.pt", map_location="cpu"))
model.eval()
print("✅ Model loaded\n")

# Load real processed data
X_train = np.load(REPO_ROOT / "data" / "processed" / "X_train.npy")
y_train = np.load(REPO_ROOT / "data" / "processed" / "y_train.npy")
print(f"X_train shape: {X_train.shape}")
print(f"y_train shape: {y_train.shape}\n")

classes = ["healthy", "imbalanced", "friction"]

# Test 5 real windows per class
for label_idx, label_name in enumerate(classes):
    idxs = np.where(y_train == label_idx)[0][:5]
    print(f"--- Real {label_name.upper()} windows ---")
    for i, idx in enumerate(idxs):
        window = X_train[idx]
        x = torch.from_numpy(window).float().unsqueeze(0).permute(0, 2, 1)
        with torch.no_grad():
            logits = model(x)
            probs = torch.softmax(logits, dim=1).numpy()[0]
        pred = classes[probs.argmax()]
        mark = "✅" if pred == label_name else "❌"
        print(f"  window {i}: pred={pred:12s} probs={probs.round(3)} {mark}")
    print()
