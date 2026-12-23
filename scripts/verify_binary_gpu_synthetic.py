#!/usr/bin/env python3
"""Minimal generated-only DL1/DL2 CUDA check, separate from the CPU suite."""
import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from verify_binary_target_compat import TARGET, require, versions


def exercise(device_name):
    """The CPU path is for local tests of this logic; it cannot attest to CUDA."""
    if device_name == "cuda":
        require(os.environ.get("CUBLAS_WORKSPACE_CONFIG"), ":4096:8", "deterministic cuBLAS setting")
    import numpy as np
    import torch
    from torch import nn
    from ddos_detection_v2.data.binary_dl import BinaryTemporal, DLConfig, _fixture_windows, require_device
    from ddos_detection_v2.data.phase66_representation import SCHEMA_SHA256, load_contract

    actual = versions(TARGET)
    if device_name == "cuda":
        require(actual, TARGET, "compute environment")
        require(torch.version.cuda, "12.1", "compiled CUDA version")
        require(torch.cuda.device_count(), 1, "one visible allocated GPU")
    device = require_device(device_name)
    torch.use_deterministic_algorithms(True)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.set_num_threads(1)
    windows = _fixture_windows(16)[:4]
    width = len(load_contract(ROOT).output_order)
    x = torch.from_numpy(np.stack([w.tensor() for w in windows])).to(device)
    y = torch.tensor([w.anchor.target for w in windows], dtype=torch.float32, device=device)
    require(tuple(x.shape), (4, 16, width), "completed-flow shape")
    summary = {}
    for name in ("DL1", "DL2"):
        config = DLConfig(name)
        repeated = []
        if device_name == "cuda":
            torch.cuda.reset_peak_memory_stats()
        start = time.monotonic()
        for _ in range(2):
            torch.manual_seed(config.seed)
            if device_name == "cuda":
                torch.cuda.manual_seed_all(config.seed)
            model = BinaryTemporal(config).to(device)
            optimizer = torch.optim.SGD(model.parameters(), lr=config.lr)
            model.train()
            logits = model(x)
            loss = nn.functional.binary_cross_entropy_with_logits(logits, y)
            require(bool(torch.isfinite(loss)), True, "finite synthetic loss")
            loss.backward()
            gradients = []
            for parameter in model.parameters():
                if parameter.grad is None or not torch.isfinite(parameter.grad).all():
                    raise ValueError(f"{name}: missing or nonfinite gradient")
                gradients.append(parameter.grad.detach().cpu().clone())
            if not any(bool(torch.count_nonzero(g)) for g in gradients):
                raise ValueError(f"{name}: all gradients are zero")
            optimizer.step()
            model.eval()
            with torch.inference_mode():
                scores = model(x).detach().cpu()
            repeated.append((logits.detach().cpu(), gradients, scores))
        for first, second in zip((repeated[0][0], *repeated[0][1], repeated[0][2]),
                                 (repeated[1][0], *repeated[1][1], repeated[1][2])):
            torch.testing.assert_close(first, second, rtol=0, atol=0)
        with tempfile.TemporaryDirectory(prefix="compat-checkpoint-") as temp:
            checkpoint = Path(temp) / "generated.pt"
            torch.save({"state": model.state_dict(), "config": asdict(config), "schema": SCHEMA_SHA256}, checkpoint)
            restored = torch.load(checkpoint, map_location="cpu", weights_only=True)
            require(restored["config"], asdict(config), "checkpoint architecture")
            require(restored["schema"], SCHEMA_SHA256, "checkpoint B schema")
            clone = BinaryTemporal(config).to(device)
            clone.load_state_dict(restored["state"], strict=True)
            clone.eval()
            with torch.inference_mode():
                torch.testing.assert_close(clone(x).detach().cpu(), repeated[-1][2], rtol=0, atol=0)
        if device_name == "cuda":
            torch.cuda.synchronize()
        summary[name] = {"deterministic_forward_backward": True, "checkpoint_reload": True,
                         "elapsed_seconds": time.monotonic() - start,
                         "peak_device_allocated_bytes": (
                             torch.cuda.max_memory_allocated() if device_name == "cuda" else None)}
    return {"scope": "generated_software_verification", "device": device_name,
            "versions": actual, "cuda_build": torch.version.cuda,
            "cudnn_version": torch.backends.cudnn.version() if device_name == "cuda" else None,
            "device_name": torch.cuda.get_device_name() if device_name == "cuda" else None,
            "schema_sha256": SCHEMA_SHA256, "models": summary}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("new private receipt path required")
    report = exercise("cuda")
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, allow_nan=False, indent=2)
        stream.write("\n")
    print("BINARY_GPU_SYNTHETIC_COMPATIBILITY=PASS")
