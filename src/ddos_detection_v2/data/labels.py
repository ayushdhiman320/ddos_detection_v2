"""Raw-label preservation and strict binary target construction."""

from __future__ import annotations

from dataclasses import dataclass


class UnknownLabelError(ValueError):
    pass


@dataclass(frozen=True)
class LabelResult:
    raw_label: str
    normalized_label: str
    target: int


class BinaryLabelMapper:
    def __init__(self, benign_label: str, attack_labels: set[str]) -> None:
        self.benign = benign_label.strip()
        self.attack_labels = {item.strip() for item in attack_labels}
        if self.benign in self.attack_labels:
            raise ValueError("BENIGN label cannot also be an attack label")

    def map(self, raw: str | None) -> LabelResult:
        raw_value = "" if raw is None else raw
        label = raw_value.strip()
        if label == self.benign:
            return LabelResult(raw_value, label, 0)
        if label in self.attack_labels:
            return LabelResult(raw_value, label, 1)
        raise UnknownLabelError(f"unrecognized or missing raw label: {raw_value!r}")
