"""Smoke tests for the fixture-based pipeline.

These run the **real** training scripts, so they would normally overwrite
``data/processed``, the model checkpoint and ``results/``. To keep a local
``pytest`` harmless, everything runs inside a temporary copy of the repo: the
scripts resolve their paths from ``__file__``, so the copy is fully isolated.

Runs fast (~45 s), no real data, no GPU. Designed for CI.
"""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent

# only what the pipeline touches; data/ is created inside the sandbox
COPY_TREES = ["src/training", "src/common", "configs", "tests/fixtures"]


@pytest.fixture(scope="session")
def sandbox() -> Path:
    """A throwaway copy of the repo, deleted when the session ends."""
    tmp = Path(tempfile.mkdtemp(prefix="mhe-smoke-"))
    for rel in COPY_TREES:
        src = REPO_ROOT / rel
        if src.is_dir():
            shutil.copytree(src, tmp / rel)
    yield tmp
    shutil.rmtree(tmp, ignore_errors=True)


def run(cmd, cwd: Path, env=None, timeout=300):
    """Run a command inside the sandbox, return (returncode, output)."""
    full_env = os.environ.copy()
    full_env["PYTHONIOENCODING"] = "utf-8"  # the scripts print emoji
    if env:
        full_env.update(env)
    result = subprocess.run(
        cmd,
        cwd=cwd,
        env=full_env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    return result.returncode, (result.stdout or "") + (result.stderr or "")


def preprocess(sandbox: Path):
    return run(
        [sys.executable, "src/training/preprocess.py"],
        sandbox,
        env={"MHE_RAW_DIR": "tests/fixtures"},
    )


def test_preprocess_fixtures(sandbox):
    """preprocess.py should run on fixtures and produce 5-channel arrays."""
    rc, out = preprocess(sandbox)
    assert rc == 0, f"preprocess failed:\n{out}"

    X_train = np.load(sandbox / "data/processed/X_train.npy")
    X_test = np.load(sandbox / "data/processed/X_test.npy")

    # 3 classes x 7 windows each = 21 windows; x3 augmentation copies = 63
    assert X_train.shape == (63, 50, 5), f"Unexpected X_train shape: {X_train.shape}"
    assert X_test.shape == (21, 50, 5), f"Unexpected X_test shape: {X_test.shape}"

    assert not np.isnan(X_train).any(), "X_train contains NaN"
    assert not np.isnan(X_test).any(), "X_test contains NaN"


def test_train_2_epochs(sandbox):
    """train.py should complete 2 epochs on fixtures without crashing."""
    if not (sandbox / "data/processed/X_train.npy").exists():
        rc, out = preprocess(sandbox)
        assert rc == 0, f"preprocess failed:\n{out}"

    rc, out = run(
        [sys.executable, "src/training/train.py"],
        sandbox,
        env={"MHE_EPOCHS": "2"},
    )
    assert rc == 0, f"train failed:\n{out}"

    ckpt = sandbox / "models/checkpoints/v3_5ch_flat_jga25.pt"
    assert ckpt.exists(), f"Checkpoint not created: {ckpt}\n{out}"
    assert ckpt.stat().st_size > 1000, "Checkpoint suspiciously small"

    metrics = sandbox / "results/reports/v3_metrics.json"
    assert metrics.exists(), "Metrics JSON not created"
