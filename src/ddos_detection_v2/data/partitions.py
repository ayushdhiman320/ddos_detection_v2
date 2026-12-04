"""Partition definitions; fitting is gated on a reviewed frozen split plan."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from .containment import (
    CONTAINMENT_POLICY_SHA256, CONTAINMENT_POLICY_VERSION,
    datetime_to_utc_ns, fingerprint_intervals,
)


class SplitPlanError(ValueError):
    pass


def parse_timestamp(value: str, naive_timezone: str = "UTC") -> datetime:
    text = value.strip()
    if not text:
        raise ValueError("empty timestamp")
    parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        if naive_timezone.upper() != "UTC":
            raise ValueError(f"unsupported naive timestamp timezone: {naive_timezone}")
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def require_phase9_sequence_gate(approval_checks: dict[str, Any]) -> None:
    """Require the independent Phase 9 review before any sequence implementation/use."""
    required = {
        "completed_flow_row_boundary_reviewed",
        "temporal_sequence_implementation_reviewed",
    }
    missing = sorted(name for name in required if approval_checks.get(name) is not True)
    if missing:
        raise SplitPlanError(f"Phase 9 sequence gate is closed; missing checks: {missing}")


def require_deployment_availability_gate(approval_checks: dict[str, Any]) -> None:
    """Require deployment-specific exporter and timing evidence separately."""
    if approval_checks.get("deployment_feature_availability_verified") is not True:
        raise SplitPlanError("deployment gate is closed; feature availability/timing verification is missing")


@dataclass(frozen=True)
class PartitionPlan:
    protocol_id: str
    status: str
    outer_cutoff_utc: datetime
    inner_fit_intervals: tuple[tuple[datetime, datetime], ...]
    inner_validation_intervals: tuple[tuple[datetime, datetime], ...]
    embargo_intervals: tuple[tuple[datetime, datetime], ...] = ()
    manifest_id: str = ""
    fold_id: str = ""
    minimum_embargo_minutes: int = 0
    role: str = "cross_validation"

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "PartitionPlan":
        if value.get("status") != "approved_frozen":
            raise SplitPlanError("fit requires a split manifest with status='approved_frozen'")
        if not value.get("protocol_id") or not value.get("manifest_id"):
            raise SplitPlanError("split manifest requires protocol_id and manifest_id")
        checks = value.get("approval_checks", {})
        required_checks = {
            "binary_class_coverage_verified",
            "raw_attack_coverage_reviewed",
            "boundary_flow_id_audit_reviewed",
            "owner_approved",
        }
        if value["protocol_id"] == "protocol_a_binary":
            required_checks.add("completed_flow_row_boundary_reviewed")
        else:
            # Preserve pre-existing requirements outside the explicitly approved
            # Protocol A gate redesign. Protocol B remains inactive.
            required_checks.add("causal_sequence_boundary_reviewed")
        missing_checks = sorted(k for k in required_checks if checks.get(k) is not True)
        if missing_checks:
            raise SplitPlanError(f"split manifest is missing required review checks: {missing_checks}")
        role = value.get("role", "cross_validation")
        if role not in {"cross_validation", "final_refit"}:
            raise SplitPlanError("manifest role must be 'cross_validation' or 'final_refit'")
        if role == "final_refit":
            final_checks = {"model_selection_locked", "final_refit_approved"}
            missing_final = sorted(k for k in final_checks if checks.get(k) is not True)
            if missing_final:
                raise SplitPlanError(f"final-refit manifest is missing required review checks: {missing_final}")
        outer = parse_timestamp(value["outer_cutoff_utc"])

        def intervals(key: str) -> tuple[tuple[datetime, datetime], ...]:
            result = []
            for item in value.get(key, []):
                start, end = parse_timestamp(item["start_utc"]), parse_timestamp(item["end_utc"])
                if start >= end:
                    raise SplitPlanError(f"invalid {key} interval: {item}")
                result.append((start, end))
            return tuple(result)

        fits = intervals("inner_fit_intervals")
        vals = intervals("inner_validation_intervals")
        embargos = intervals("embargo_intervals")
        if not fits or (role == "cross_validation" and not vals):
            raise SplitPlanError("frozen CV manifests require fit and validation intervals; final-refit manifests require fit intervals")
        groups = {"fit": fits, "validation": vals, "embargo": embargos}
        for name, items in groups.items():
            for i, (start, end) in enumerate(items):
                if end > outer:
                    raise SplitPlanError(f"{name} interval must end before outer validation cutoff")
                if any(max(start, a) < min(end, b) for a, b in items[i + 1 :]):
                    raise SplitPlanError(f"{name} intervals overlap")
        for left_name, right_name in (("fit", "validation"), ("fit", "embargo"), ("validation", "embargo")):
            if any(max(a, c) < min(b, d) for a, b in groups[left_name] for c, d in groups[right_name]):
                raise SplitPlanError(f"{left_name} and {right_name} intervals overlap")
        minimum_embargo = value.get("minimum_embargo_minutes", 0)
        if isinstance(minimum_embargo, bool) or not isinstance(minimum_embargo, int) or minimum_embargo < 0:
            raise SplitPlanError("minimum_embargo_minutes must be a non-negative integer")
        if vals and any(end > min(start for start, _ in vals) for _, end in fits):
            raise SplitPlanError("every fit interval must precede every validation interval")
        if minimum_embargo and vals:
            fit_end = max(end for _, end in fits)
            validation_start = min(start for start, _ in vals)
            gap_minutes = (validation_start - fit_end).total_seconds() / 60
            if gap_minutes < minimum_embargo:
                raise SplitPlanError(f"fit-to-validation gap is shorter than minimum embargo ({minimum_embargo} minutes)")
            cursor = fit_end
            for start, end in sorted(embargos):
                if end <= cursor or start > cursor:
                    continue
                cursor = max(cursor, end)
                if cursor >= validation_start:
                    break
            if cursor < validation_start:
                raise SplitPlanError("embargo intervals do not cover the complete fit-to-validation gap")
        plan = cls(value["protocol_id"], value["status"], outer, fits, vals, embargos, value["manifest_id"], value.get("fold_id", ""), minimum_embargo, role)
        # Frozen Protocol A manifests carry explicit evidence that the approved
        # row-boundary gate and exact interval/policy fingerprints were reviewed.
        # Synthetic and legacy internal fixtures without this optional evidence
        # continue through the mandatory gate checks above.
        if value["protocol_id"] == "protocol_a_binary" and value.get("freeze_approval_evidence"):
            policy = value.get("containment_policy", {})
            gates = value.get("gate_separation", {})
            if policy.get("version") != CONTAINMENT_POLICY_VERSION or policy.get("sha256") != CONTAINMENT_POLICY_SHA256:
                raise SplitPlanError("frozen Protocol A manifest containment policy is missing or outdated")
            if value.get("split_intervals_sha256") != fingerprint_intervals(plan):
                raise SplitPlanError("frozen Protocol A manifest interval fingerprint mismatch")
            if checks.get("completed_flow_row_boundary_reviewed") is not True or gates.get("phase5_completed_flow_row_boundary_reviewed") is not True:
                raise SplitPlanError("frozen Protocol A manifest lacks explicit Phase 5 row-boundary approval")
            if checks.get("temporal_sequence_implementation_reviewed") is not False or checks.get("deployment_feature_availability_verified") is not False:
                raise SplitPlanError("Phase 9 and deployment gates must remain independent and inactive")
            if gates.get("phase9_temporal_sequence_implementation_reviewed") is not False or gates.get("deployment_feature_availability_verified") is not False:
                raise SplitPlanError("frozen Protocol A manifest cannot activate sequence or deployment gates")
            if not value["freeze_approval_evidence"].get("support_audit") or not value["freeze_approval_evidence"].get("decision_id"):
                raise SplitPlanError("frozen Protocol A manifest lacks its audit/decision references")
        return plan

    def assign(self, timestamp: datetime) -> str:
        for start, end in self.embargo_intervals:
            if start <= timestamp < end:
                return "embargo"
        if timestamp >= self.outer_cutoff_utc:
            return "outer_validation"
        if any(start <= timestamp < end for start, end in self.inner_validation_intervals):
            return "inner_validation"
        if any(start <= timestamp < end for start, end in self.inner_fit_intervals):
            return "inner_fit"
        return "excluded"

    def assign_ns(
        self, timestamp_ns: int, *, outer_end_ns: int | None = None,
    ) -> tuple[str, tuple[int, int] | None]:
        """Route first, returning the exact assigned half-open interval bounds.

        Disjoint fit intervals are considered independently. Outer rows are assigned
        as before, but have usable bounds only when an explicit source-day end is
        supplied by the November diagnostic caller.
        """
        for start, end in self.embargo_intervals:
            left, right = datetime_to_utc_ns(start), datetime_to_utc_ns(end)
            if left <= timestamp_ns < right:
                return "embargo", (left, right)
        cutoff = datetime_to_utc_ns(self.outer_cutoff_utc)
        if timestamp_ns >= cutoff:
            if outer_end_ns is not None and timestamp_ns < outer_end_ns:
                return "outer_validation", (cutoff, outer_end_ns)
            return "outer_validation", None
        for name, intervals in (
            ("inner_validation", self.inner_validation_intervals),
            ("inner_fit", self.inner_fit_intervals),
        ):
            for start, end in intervals:
                left, right = datetime_to_utc_ns(start), datetime_to_utc_ns(end)
                if left <= timestamp_ns < right:
                    return name, (left, right)
        return "excluded", None


def validate_partition_coverage(counts: dict[str, dict[str, int]], required_labels: set[str]) -> list[str]:
    issues: list[str] = []
    for part in ("inner_fit", "inner_validation"):
        present = {label for label, n in counts.get(part, {}).items() if n > 0}
        missing = sorted(required_labels - present)
        if missing:
            issues.append(f"{part} missing raw attack labels: {missing}")
        present_counts = counts.get(part, {})
        benign = present_counts.get("BENIGN", 0) > 0
        attack = any(n > 0 and label != "BENIGN" for label, n in present_counts.items())
        if not benign:
            issues.append(f"{part} has no BENIGN rows")
        if not attack:
            issues.append(f"{part} has no ATTACK rows")
    return issues


def sampled_flow_id_overlap(fit_ids: set[str], validation_ids: set[str]) -> dict[str, int | str]:
    """Exact overlap among caller-supplied bounded boundary samples; not event identity proof."""
    left = {value.strip() for value in fit_ids if value and value.strip()}
    right = {value.strip() for value in validation_ids if value and value.strip()}
    shared = left & right
    return {
        "method": "exact string intersection within supplied boundary samples",
        "fit_sample_unique_ids": len(left),
        "validation_sample_unique_ids": len(right),
        "shared_sample_ids": len(shared),
        "limitation": "Flow ID may be a reusable 5-tuple; sample overlap is a screening signal, not proof of duplicate event leakage.",
    }


def validate_fold_collection(manifests: list[dict[str, Any]]) -> list[PartitionPlan]:
    """Validate independent fold manifests and disjoint validation intervals."""
    if not manifests:
        raise SplitPlanError("at least one fold manifest is required")
    plans = [PartitionPlan.from_dict(value) for value in manifests]
    if any(plan.role != "cross_validation" for plan in plans):
        raise SplitPlanError("fold collection accepts cross-validation manifests only")
    if len({plan.protocol_id for plan in plans}) != 1:
        raise SplitPlanError("all folds must use the same protocol")
    if len({plan.outer_cutoff_utc for plan in plans}) != 1:
        raise SplitPlanError("all folds must preserve the same outer cutoff")
    identifiers = [plan.fold_id or plan.manifest_id for plan in plans]
    if len(identifiers) != len(set(identifiers)):
        raise SplitPlanError("fold IDs must be unique")
    validation = sorted((start, end, plan.fold_id or plan.manifest_id) for plan in plans for start, end in plan.inner_validation_intervals)
    for (_, previous_end, previous_id), (start, _, fold_id) in zip(validation, validation[1:]):
        if start < previous_end:
            raise SplitPlanError(f"validation intervals overlap between {previous_id} and {fold_id}")
    return plans
