"""Torch binary sequence models and a synthetic-only checkpointed exercise."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path
import time

import numpy as np
import torch
from torch import nn

from .binary_evaluation import BinaryMetrics
from .binary_ml import sample_fit_indices, validate_matrix
from .binary_sequences import LENGTHS, Flow, WIDTH, build_generated_windows, generated_window_batches, verify_sequence_coverage
from .phase64_runtime import peak_memory
from .phase66_representation import SCHEMA_SHA256, load_contract, sha256


@dataclass(frozen=True)
class DLConfig:
    model_id: str
    length: int = 16
    hidden: int = 32
    channels: int = 32
    kernel: int = 3
    dropout: float = 0.15
    lr: float = 0.001
    batch_size: int = 16
    epochs: int = 2
    patience: int = 2
    lr_patience: int = 1
    seed: int = 20261202
    positive_loss_weight: float = 1.0

    def __post_init__(self):
        if (self.model_id not in {"DL1","DL2"} or self.length not in LENGTHS or
                min(self.hidden,self.channels,self.kernel,self.batch_size,self.epochs,self.patience,self.lr_patience) < 1
                or self.kernel % 2 != 1 or not 0 <= self.dropout < 1 or
                not np.isfinite(self.lr) or self.lr <= 0 or
                not np.isfinite(self.positive_loss_weight) or self.positive_loss_weight <= 0):
            raise ValueError("invalid binary temporal configuration")


class BinaryTemporal(nn.Module):
    def __init__(self, config: DLConfig):
        super().__init__()
        self.config = config
        self.convolution = (nn.Sequential(nn.Conv1d(WIDTH,config.channels,config.kernel,padding=config.kernel//2),
                                          nn.ReLU()) if config.model_id=="DL2" else None)
        self.recurrent = nn.LSTM(config.channels if self.convolution else WIDTH,config.hidden,
                                 batch_first=True,bidirectional=True)
        self.output = nn.Sequential(nn.Dropout(config.dropout),nn.Linear(2*config.hidden,1))

    def forward(self, observed):
        if (observed.ndim != 3 or observed.shape[1:] != (self.config.length,WIDTH)
                or not observed.is_floating_point() or not torch.isfinite(observed).all()):
            raise ValueError("tensor must be [batch, completed_flow_sequence_length, 59]")
        encoded = self.convolution(observed.transpose(1,2)).transpose(1,2) if self.convolution else observed
        _,(hidden,_) = self.recurrent(encoded)
        # Both directions see only completed observations at the final anchor decision.
        return self.output(torch.cat((hidden[-2],hidden[-1]),dim=1)).squeeze(-1)


def require_device(name):
    if name == "cpu":
        return torch.device("cpu")
    if name == "cuda" and torch.cuda.is_available():
        if torch.cuda.device_count() != 1:
            raise ValueError("CUDA requires exactly one scheduler-visible GPU")
        return torch.device("cuda")
    raise ValueError("requested CPU/CUDA runtime is unavailable")


def refuse_real_temporal_training(*_args, **_kwargs):
    raise PermissionError("real DL training is closed before source, sequence or checkpoint access")


def evaluate_temporal_batches(model, batches, device):
    """Score validated batches through the shared fixed-threshold accumulator."""
    metrics = BinaryMetrics()
    model.eval()
    with torch.inference_mode():
        for values, targets, raw_labels in batches:
            x = torch.as_tensor(values, dtype=torch.float32, device=device)
            scores = torch.sigmoid(model(x)).cpu().numpy()
            metrics.update(scores, targets, raw_labels)
    return metrics.report()


def evaluate_generated_validation_segments(model, segments, *, fold, expected_segments=None):
    """Score generated held-out windows only, releasing metrics after coverage reconciliation."""
    seen = set()
    verified = []

    def batches():
        for replay, rows, expected_raw in segments:
            scope = replay.segment
            if (scope[0] != fold or scope[1] != "inner_validation" or scope in seen
                    or replay.length != model.config.length):
                raise ValueError("wrong or repeated held-out temporal segment")
            if expected_segments is not None and (scope not in expected_segments or expected_segments[scope] != expected_raw):
                raise ValueError("held-out temporal segment differs from its independent declaration")
            seen.add(scope)
            yield from generated_window_batches(replay.windows(rows), segment=scope, length=model.config.length,
                                                batch_size=model.config.batch_size)
            verified.append(verify_sequence_coverage(replay.report(), expected_raw_input=expected_raw))

    metrics = evaluate_temporal_batches(model, batches(), require_device("cpu"))
    emitted = sum(item["emitted_windows"] for item in verified)
    if (not emitted or metrics["evaluated_rows"] != emitted
            or (expected_segments is not None and seen != expected_segments.keys())):
        raise ValueError("held-out temporal evaluation lacks complete window support")
    return {"scope": "generated_temporal_validation_only", "fold": fold,
            "segments": len(verified), "verified_window_rows": emitted, "metrics": metrics}


def _fixture_windows(length):
    vectors = []
    for partition, offset, count in (("inner_fit",0,64),("inner_fit",500_000,40),("inner_validation",1_000_000,40)):
        for i in range(count):
            target = (i//4)%2
            values = tuple((target*.35 + ((i+j*7)%31)/31) for j in range(WIDTH))
            vectors.append(Flow("fold-2",partition,"generated",str(offset),offset+i,offset+(i+1)*5000,1,
                                (offset,offset+400_000),values,target,"Syn" if target else "BENIGN"))
    return list(build_generated_windows(vectors,length=length))


def _fit_temporal_batches(config, fit_batches, tuning_batches, output, device):
    """Shared bounded training core. Each factory supplies a fresh fit-side replay per epoch."""
    model = BinaryTemporal(config).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=config.lr)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, patience=config.lr_patience)
    criterion = nn.BCEWithLogitsLoss(pos_weight=torch.tensor(config.positive_loss_weight, device=device))

    def epoch(batches, *, train):
        model.train(train)
        total, rows, steps = 0.0, 0, 0
        with torch.set_grad_enabled(train):
            for values, targets in batches:
                x = torch.as_tensor(values, dtype=torch.float32, device=device)
                y = torch.as_tensor(targets, dtype=torch.float32, device=device)
                if (y.ndim != 1 or not 1 <= len(y) <= config.batch_size or len(y) != len(x)
                        or not ((y == 0) | (y == 1)).all()):
                    raise ValueError("bounded temporal batches require aligned binary targets")
                if train:
                    optimizer.zero_grad(set_to_none=True)
                loss = criterion(model(x), y)
                numeric = float(loss.detach())
                if not np.isfinite(numeric):
                    raise ValueError("temporal epoch produced nonfinite loss")
                if train:
                    loss.backward()
                    optimizer.step()
                total += numeric * len(y)
                rows += len(y)
                steps += 1
        if not rows:
            raise ValueError("fit and fit-only tuning each require complete, nonempty batches")
        return total / rows, rows, steps

    best, stale, checkpoint = float("inf"), 0, None
    history = []
    for index in range(config.epochs):
        fit_loss, fit_rows, steps = epoch(fit_batches(), train=True)
        loss, tuning_rows, _ = epoch(tuning_batches(), train=False)
        if history and (fit_rows, tuning_rows) != (history[0]["fit_rows"], history[0]["tuning_rows"]):
            raise ValueError("temporal fit-side row support changed between epochs")
        history.append({"epoch": index + 1, "fit_loss": fit_loss, "fit_only_tuning_loss": loss,
                        "fit_rows": fit_rows, "tuning_rows": tuning_rows, "train_steps": steps,
                        "learning_rate": optimizer.param_groups[0]["lr"]})
        scheduler.step(loss)
        if loss < best:
            best, stale = loss, 0
            checkpoint = output / f"epoch_{index + 1:03d}.pt"
            with checkpoint.open("xb") as stream:
                torch.save({"model_id": config.model_id, "schema_sha256": SCHEMA_SHA256,
                            "state": model.state_dict(), "config": asdict(config)}, stream)
        else:
            stale += 1
            if stale >= config.patience:
                break
    return checkpoint, history


def _load_temporal_checkpoint(config, checkpoint, device):
    verified = torch.load(checkpoint, map_location=device, weights_only=True)
    if (verified["schema_sha256"], verified["config"], verified["model_id"]) != (
            SCHEMA_SHA256, asdict(config), config.model_id):
        raise ValueError("wrong temporal checkpoint identity")
    model = BinaryTemporal(config).to(device)
    model.load_state_dict(verified["state"])
    return model


def run_generated_dl(config, output):
    started = time.perf_counter()
    output = Path(output)
    output.mkdir(exist_ok=False)
    torch.manual_seed(config.seed)
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    device = require_device("cpu")
    windows = _fixture_windows(config.length)
    root = Path(__file__).resolve().parents[3]
    order = load_contract(root).output_order
    x = torch.from_numpy(validate_matrix(np.stack([w.tensor() for w in windows]),order,order,temporal=True)).to(device)
    y = torch.tensor([w.anchor.target for w in windows],dtype=torch.float32,device=device)
    samples,support = sample_fit_indices([(w.anchor.partition if w.anchor.monitored_group == "0" else "separate",
                                            w.anchor.raw_label,str(w.anchor.ordinal)) for w in windows],
                                         cap=32,seed=config.seed,benign_min=8,attack_min=8)
    tuning = [i for i,w in enumerate(windows) if w.anchor.monitored_group == "500000"]
    validation = [i for i,w in enumerate(windows) if w.anchor.partition == "inner_validation"]
    generator = torch.Generator().manual_seed(config.seed)

    def batches_for(ids):
        for offset in range(0, len(ids), config.batch_size):
            batch = ids[offset:offset + config.batch_size]
            yield x[batch], y[batch]

    def fit_batches():
        ids = torch.tensor(samples)[torch.randperm(len(samples), generator=generator)].tolist()
        return batches_for(ids)

    checkpoint, history = _fit_temporal_batches(config, fit_batches, lambda: batches_for(tuning), output, device)
    loaded = _load_temporal_checkpoint(config, checkpoint, device)
    batches = ((x[ids], y[ids].cpu().numpy(), [windows[i].anchor.raw_label for i in ids])
               for start in range(0, len(validation), config.batch_size)
               for ids in [validation[start:start + config.batch_size]])
    metrics = evaluate_temporal_batches(loaded, batches, device)
    peak,method = peak_memory()
    result = {"scope":"generated_synthetic_software_verification","status":"complete","fold_id":2,
              "model_id":config.model_id,"representation_sha256":SCHEMA_SHA256,
              "preprocessing_artifact_sha256":None,"feature_fixture":"generated finite sequence vectors",
              "model_artifact_sha256":sha256(checkpoint.read_bytes()),"sample_support":support,
              "hyperparameters":asdict(config),"seeds":{"fit":config.seed},"sequence_length":config.length,
              "train_steps":sum(row["train_steps"] for row in history),"fit_history":history,
              "metrics":metrics,"software":{"torch":str(torch.__version__),"device":"cpu",
                                                     "deterministic_algorithms":torch.are_deterministic_algorithms_enabled()},
              "resource_usage":{"elapsed_seconds":time.perf_counter()-started,"peak_memory_bytes":peak,"memory_method":method}}
    with (output/"result.json").open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(result,stream,indent=2,allow_nan=False);stream.write("\n")
    return result
