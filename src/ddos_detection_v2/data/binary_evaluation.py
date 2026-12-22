"""Streaming Protocol A binary metrics; never retains per-row scores."""
from collections import Counter
import json

import numpy as np

THRESHOLD = 0.5


def _ratio(numerator, denominator):
    return numerator / denominator if denominator else None


class BinaryMetrics:
    def __init__(self):
        self.matrix = np.zeros((2, 2), dtype=np.int64)
        self.attack_support = Counter()
        self.attack_hits = Counter()

    def update(self, scores, targets, raw_labels):
        scores = np.asarray(scores, dtype=np.float64)
        targets = np.asarray(targets)
        labels = list(raw_labels)
        if (scores.ndim != 1 or targets.shape != scores.shape or len(labels) != len(scores)
                or not np.isfinite(scores).all() or np.any((scores < 0) | (scores > 1))
                or not np.isin(targets, [0, 1]).all()
                or any(not isinstance(label, str) or not label or (label == "BENIGN") != (target == 0)
                       for label, target in zip(labels, targets))):
            raise ValueError("binary scores, targets and verbatim raw labels must align")
        predictions = scores >= THRESHOLD
        np.add.at(self.matrix, (targets.astype(np.intp), predictions.astype(np.intp)), 1)
        for label, actual, predicted in zip(labels, targets, predictions):
            if actual == 1:
                self.attack_support[label] += 1
                self.attack_hits[label] += int(predicted)

    def report(self):
        tn, fp, fn, tp = map(int, self.matrix.flat)
        benign = {"precision": _ratio(tn, tn + fn), "recall": _ratio(tn, tn + fp),
                  "f1": _ratio(2*tn, 2*tn + fp + fn), "support": tn+fp}
        attack = {"precision": _ratio(tp, tp + fp), "recall": _ratio(tp, tp + fn),
                  "f1": _ratio(2*tp, 2*tp + fp + fn), "support": tp+fn}
        def mean(a, b):
            return (a+b)/2 if a is not None and b is not None else None
        return {
            "threshold": THRESHOLD, "confusion_actual_by_predicted": self.matrix.tolist(),
            "reporting_order": ["BENIGN", "ATTACK"], "class_metrics": {"BENIGN": benign,"ATTACK": attack},
            "macro_f1": mean(benign["f1"], attack["f1"]), "balanced_accuracy": mean(benign["recall"], attack["recall"]),
            "benign_fpr": _ratio(fp, tn+fp), "attack_recall": attack["recall"],
            "evaluated_rows": tn+fp+fn+tp, "attack_prevalence": _ratio(tp+fn, tn+fp+fn+tp),
            "raw_attack_recall": {k: {"support": n, "recall": self.attack_hits[k]/n}
                                  for k,n in sorted(self.attack_support.items())},
            "roc_auc": None, "pr_auc": None,
            "score_metric_note": "Not measured by streaming threshold counts; no per-row scores retained.",
        }


def summarize_folds(results):
    folds = {}
    identities = set()
    for row in results:
        fold = row["fold_id"]
        if fold in folds or fold not in {1, 2, 3} or row["status"] != "complete":
            raise ValueError("duplicate, invalid or incomplete fold result")
        folds[fold] = row["metrics"]
        identities.add((row["model_id"], row["representation_sha256"], row["scope"],
                        json.dumps(row.get("hyperparameters", {}), sort_keys=True),
                        json.dumps(row.get("seeds", {}), sort_keys=True)))
    if len(identities) > 1:
        raise ValueError("consolidation requires matched model, representation, scope, settings and seeds")
    primary = [folds.get(fold, {}).get("macro_f1") for fold in (2,3)]
    return {"primary_folds": {str(fold):folds.get(fold) for fold in (2,3)},
            "primary_macro_f1_mean": sum(primary)/2 if all(x is not None for x in primary) else None,
            "fold1_stress": folds.get(1)}
