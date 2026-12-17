#!/usr/bin/env python3
"""Read-only verification of the accepted Fold 2 Phase 5 fitted artifact."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from ddos_detection_v2.data.artifacts import fingerprint_json

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ddos_detection_v2.data.config import load_config  # noqa: E402
from ddos_detection_v2.data.phase6_source_adapter import FOLD_IDS, _load_plans  # noqa: E402
from ddos_detection_v2.data.phase6_statistics import preflight_phase5_artifact_identity  # noqa: E402

EXPECTED_ARTIFACT_SHA256 = "ed919521df1f13314a225bbfa2a728f05aaa192795a7c9756c00a42d2b16f4e1"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact", type=Path)
    parser.add_argument("--expected-sha256", default=EXPECTED_ARTIFACT_SHA256)
    args = parser.parse_args()
    artifact = args.artifact.resolve(strict=True)
    actual_sha = hashlib.sha256(artifact.read_bytes()).hexdigest()
    if actual_sha != args.expected_sha256:
        parser.error(f"Fold 2 artifact SHA256 mismatch: {actual_sha}")
    config = load_config(ROOT / "configs/data/protocol_a_binary.json")
    plan = _load_plans(ROOT)[FOLD_IDS[1]]
    identity = preflight_phase5_artifact_identity(artifact, plan=plan,
        feature_order=config["feature_allowlist"], config=config)
    print(json.dumps({"status": "verified", "artifact_path": str(artifact),
        "artifact_sha256": actual_sha, "fitted_state_sha256": identity["fitted_state_sha256"],
        "fold_id": identity["fold_id"], "manifest_id": identity["split_manifest_id"],
        "schema_fingerprint_sha256": identity["schema_fingerprint_sha256"],
        "feature_order_sha256": fingerprint_json(identity["feature_order"]),
        "config_fingerprint_sha256": identity["resolved_config_sha256"],
        "split_intervals_sha256": identity["split_intervals_sha256"],
        "containment_policy_sha256": identity["containment_policy_sha256"]},
        indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
