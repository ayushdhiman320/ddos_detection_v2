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


def fold_metric_table(summaries):
    """Expose measured per-fold values for reporting without filling missing folds."""
    for model, summary in sorted(summaries.items()):
        folds = {"1": summary["fold1_stress"], **summary["primary_folds"]}
        for fold, metrics in sorted(folds.items()):
            if metrics is None:
                continue
            yield {"model_id": model, "fold_id": int(fold), "role": "stress" if fold == "1" else "primary",
                   **{key: metrics[key] for key in ("evaluated_rows", "threshold", "macro_f1",
                                                   "balanced_accuracy", "benign_fpr", "attack_recall")}}


def plot_fold_metric_table(rows, *, metric, evidence_label):
    """Render a fold table to an Agg figure. The caller owns provenance and publication."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    labels = {"macro_f1": "Macro-F1", "balanced_accuracy": "Balanced accuracy",
              "benign_fpr": "BENIGN false-positive rate", "attack_recall": "ATTACK recall"}
    if metric not in labels or not isinstance(evidence_label, str) or not evidence_label.strip():
        raise ValueError("select a supported metric and identify its evidence")
    cohorts = {}
    for row in rows:
        key = row["model_id"], row["fold_id"]
        value = row[metric]
        if (key in cohorts or key[1] not in {1, 2, 3}
                or row["role"] != ("stress" if key[1] == 1 else "primary")
                or (value is not None and (not np.isfinite(value) or not 0 <= value <= 1))):
            raise ValueError("invalid or repeated fold metric")
        cohorts[key] = value
    if not any(value is not None for value in cohorts.values()):
        raise ValueError("no measured values for the selected fold metric")
    models = sorted({model for model, _ in cohorts})
    figure = Figure(figsize=(7.1, 3.6), layout="constrained", facecolor="white")
    FigureCanvasAgg(figure)
    axes = figure.subplots()
    for fold, offset, marker, color, name in (
            (1, -0.2, "o", "#A04716", "Fold 1 (stress)"),
            (2, 0, "s", "#0072B2", "Fold 2 (primary)"),
            (3, 0.2, "^", "#007F5F", "Fold 3 (primary)")):
        points = [(i + offset, cohorts[(model, fold)]) for i, model in enumerate(models)
                  if cohorts.get((model, fold)) is not None]
        if points:
            x, y = zip(*points)
            axes.scatter(x, y, marker=marker, color=color, label=name)
    axes.set(xticks=range(len(models)), xticklabels=models, ylim=(-0.03, 1.03), ylabel=labels[metric],
             title=evidence_label)
    axes.legend()
    return figure
