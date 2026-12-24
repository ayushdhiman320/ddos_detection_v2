"""Review a single binary learner authorization without opening input paths."""
from datetime import datetime
import re

from .binary_evaluation import THRESHOLD
from .binary_ml import MODELS, SEED, refuse_real_training
from .containment import CONTAINMENT_POLICY_SHA256, fingerprint_intervals
from .phase66_acquisition import FOLD_HASHES, load_frozen_scope
from .phase66_representation import DECISION_SHA256, SCHEMA_SHA256, _json_bytes, _strict_json, _validate_artifact, sha256

PILOT_PATH = "reports/dataset/phase6/phase66_b_operational_freeze_review_v1/ml_pilot_proposal_v1.json"
PILOT_SHA = "099827a7c1b490f90105d70eec8a6ff8ff7770c79f916e327be47b252bf0ebfc"
ACQUISITION_ARCHIVE_SHA = "9c21f38e3a937d763a073fc4e355e187a471d52f5f87da1c144efd12f1278b85"
DIGEST_FIELDS = {"artifact_sha256", "bundle_sha256", "source_inventory_sha256", "acquisition_approval_sha256"}


def _digest(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _absolute_posix(value):
    return (isinstance(value, str) and value.startswith("/") and not value.endswith("/")
            and all(segment and segment not in {".", ".."} and not any(c in segment for c in "\0\n\r\\")
                    for segment in value.split("/")[1:]))


def learner_binding(root, *, model, fold, run_id, learner_release, preprocessing, source_root, output_dir, execution=None):
    """Construct expected review fields independently of a submitted owner record."""
    if (model not in MODELS or type(fold) is not int or fold not in FOLD_HASHES
            or not isinstance(run_id, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,95}", run_id)):
        raise ValueError("invalid learner model/fold/run identity")
    if (set(learner_release) != {"release_id", "commit", "archive_sha256", "manifest_sha256", "file_index_sha256"}
            or not re.fullmatch(r"[a-zA-Z0-9_-]+", learner_release["release_id"])
            or not re.fullmatch(r"[0-9a-f]{40}", learner_release["commit"])
            or not all(_digest(learner_release[key]) for key in ("archive_sha256", "manifest_sha256", "file_index_sha256"))):
        raise ValueError("incomplete learner release identity")
    if (not _absolute_posix(source_root) or not _absolute_posix(output_dir)
            or any(p.casefold() in {"csv-01-12", "csv-03-11"} for p in source_root.split("/") + output_dir.split("/"))
            or not output_dir.endswith(f"/{model}/fold_{fold}/{SEED}/{run_id}")
            or output_dir.startswith(source_root + "/") or source_root.startswith(output_dir + "/")):
        raise ValueError("learner output or source scope differs")
    if (set(preprocessing) != DIGEST_FIELDS | {"model", "fold", "acquisition_release_archive_sha256"}
            or type(preprocessing["fold"]) is not int
            or (preprocessing["model"], preprocessing["fold"], preprocessing["acquisition_release_archive_sha256"])
            != (model, fold, ACQUISITION_ARCHIVE_SHA) or not all(_digest(preprocessing[k]) for k in DIGEST_FIELDS)):
        raise ValueError("missing or mismatched model/fold-bound production preprocessing")
    plan, reference = load_frozen_scope(root, fold)
    payload = (root / PILOT_PATH).read_bytes().replace(b"\r\n", b"\n")
    if sha256(payload) != PILOT_SHA:
        raise ValueError("published pilot proposal changed")
    pilot = _strict_json(payload)
    if pilot["training_approved"] is not False or pilot["attack_threshold"] != THRESHOLD:
        raise ValueError("pilot scope or D040 threshold differs")
    manifest, support = FOLD_HASHES[fold]
    if execution is not None:
        if (set(execution) != {"artifact_path", "source_metadata_sha256", "lustre_mount"}
                or not _digest(execution["source_metadata_sha256"])
                or not all(_absolute_posix(execution[key]) for key in ("artifact_path", "lustre_mount"))
                or not output_dir.startswith(execution["lustre_mount"] + "/")
                or execution["artifact_path"].startswith(source_root + "/")
                or execution["artifact_path"].startswith(output_dir + "/")):
            raise ValueError("invalid learner execution paths or source metadata binding")
    return {"schema": "d075-binary-learner-pilot-run-v1", "operation": "protocol_a_binary_bounded_pilot",
            "model": model, "fold_id": plan.fold_id, "run_id": run_id, "learner_release": learner_release,
            "preprocessing": preprocessing, "source_root": source_root, "output_dir": output_dir,
            "decision_sha256": DECISION_SHA256, "schema_sha256": SCHEMA_SHA256,
            "manifest_sha256_lf": manifest, "support_reference_sha256_lf": support,
            "split_intervals_sha256": fingerprint_intervals(plan), "containment_sha256": CONTAINMENT_POLICY_SHA256,
            "pilot_sha256_lf": PILOT_SHA, "seed": SEED, "fit_cap": pilot["fit_cap"],
            "fit_quotas": pilot["fit_quotas_by_fold"][str(fold)], "weighting": pilot["weighting"],
            "model_preset": pilot["models"][model], "resolved_parameters": pilot["explicit_parameter_resolution"][model],
            "runtime": pilot["learner_runtime"], "expected_fit": reference["partitions"]["inner_fit"],
            "expected_validation": reference["partitions"]["inner_validation"],
            "attack_threshold": THRESHOLD, **({"execution": execution} if execution is not None else {})}


def verify_learner_grant(raw, expected_sha, binding):
    """Validate exact bytes against expected context. No grant or run is created."""
    if not _digest(expected_sha) or sha256(raw) != expected_sha:
        raise PermissionError("learner approval checksum does not match")
    record = _strict_json(raw)
    approval = {"owner_approved", "decision_reference", "reviewed_by", "reviewed_at_utc"}
    if (set(record) != set(binding) | approval or record["owner_approved"] is not True
            or any(not isinstance(record[k], str) or not record[k].strip() for k in approval - {"owner_approved"})
            or any(_json_bytes(record[key]) != _json_bytes(value) for key, value in binding.items())):
        raise PermissionError("learner approval requires exact owner-reviewed model/fold/run binding")
    date = record["reviewed_at_utc"]
    if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z", date):
        raise PermissionError("learner review timestamp must use UTC")
    datetime.fromisoformat(date.replace("Z", "+00:00"))
    return expected_sha


def expected_production_acceptance(binding):
    """Exact receipt fields for independent review of a completed acquisition."""
    return {
        "schema": "d075-production-preprocessing-acceptance-v1",
        "scope": "real_november_fold_inner_fit", "accepted": True,
        "fold_id": binding["fold_id"], "preprocessing": binding["preprocessing"],
        "decision_sha256": binding["decision_sha256"], "schema_sha256": binding["schema_sha256"],
        "split_intervals_sha256": binding["split_intervals_sha256"], "containment_sha256": binding["containment_sha256"],
        "support_reference_sha256_lf": binding["support_reference_sha256_lf"],
        "fit_support": binding["expected_fit"], "source_traversals": 2,
        "pbs_exit_status": 0, "application_exit_status": 0, "complete_bundle_verified": True,
    }


def verify_production_acceptance(raw, expected_sha, binding):
    """Reconcile a separately reviewed production acquisition receipt without opening artifacts."""
    if not _digest(expected_sha) or sha256(raw) != expected_sha:
        raise PermissionError("production acceptance receipt checksum differs")
    expected = expected_production_acceptance(binding)
    receipt = _strict_json(raw)
    if _json_bytes(receipt) != _json_bytes(expected):
        raise PermissionError("production acceptance does not match this learner and completed acquisition")
    return expected_sha


def check_production_learner_inputs(*, binding, approval, acquisition_acceptance, artifact_bytes, contract, plan):
    """Reconcile already-read bytes at the future worker boundary; no path or fit is opened."""
    verify_learner_grant(*approval, binding)
    verify_production_acceptance(*acquisition_acceptance, binding)
    provenance = binding["preprocessing"]
    if (sha256(artifact_bytes) != provenance["artifact_sha256"] or plan.fold_id != binding["fold_id"]
            or fingerprint_intervals(plan) != binding["split_intervals_sha256"]):
        raise PermissionError("worker artifact bytes or frozen fold identity differ")
    artifact = _strict_json(artifact_bytes)
    from .phase66_b_activation import PRODUCER

    if artifact["software"] != PRODUCER:
        raise PermissionError("worker preprocessing artifact producer differs")
    state, scale = _validate_artifact(artifact, contract, plan, MODELS[binding["model"]][0],
                                      provenance["source_inventory_sha256"], production=True)
    fit = binding["expected_fit"]
    labels = {"BENIGN": fit["eligible_binary_class_rows"]["BENIGN"], **fit["eligible_raw_attack_label_rows"]}
    if state.fit_row_count != fit["eligible_rows"] or state.fit_raw_label_counts != labels:
        raise PermissionError("worker preprocessing artifact fit support differs")
    return state, scale


def refuse_unactivated_learner(*_args, **_kwargs):
    """Real learner access remains closed even if a test binding can be validated."""
    refuse_real_training()
