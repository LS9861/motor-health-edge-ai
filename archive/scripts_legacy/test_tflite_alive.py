# scripts/test_torch_alive.py
#
# Checks that the trained PyTorch model (v3_6ch_flat.pt) responds to different
# inputs. If it does, then training was OK and the problem is only in the
# quantized .tflite. If not, we have to retrain.

import sys
import torch
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src" / "training"))
from model import MotorCNN1D

CKPT = REPO_ROOT / "models" / "checkpoints" / "v3_6ch_flat.pt"
model = MotorCNN1D(in_channels=6, n_classes=3)
model.load_state_dict(torch.load(CKPT, map_location="cpu"))
model.eval()

with torch.no_grad():
    for label, fill in [("zeros", 0.0), ("ones", 0.5), ("random", None)]:
        if fill is not None:
            x = torch.full((1, 6, 50), fill, dtype=torch.float32)
        else:
            x = torch.randn(1, 6, 50)
        logits = model(x)
        print(f"{label:8s} → {logits.numpy().flatten()}")