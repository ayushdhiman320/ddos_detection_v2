"""Production acquisition contract preparation with independently closed real boundaries."""
from pathlib import Path
import re

from .phase64_runtime import require_fixture_root
from .phase66_acquisition import CHUNK_SIZE, FOLD_HASHES, MIN_HEADROOM, RESOURCES, SOURCE_ALLOWLIST, _BoundRows, _fit_bound_generated
from .phase66_representation import (
    _artifact_binding, _json_bytes, _save_new_artifact, _strict_json, _validate_artifact, sha256,
)
from .support_reference import verify_support_reference

RELEASE = "phase66_b_acquisition_candidate_v1"
BUNDLE_SCHEMA = "phase66-b-acquisition-bundle-v1"
MODELS = {"ML1": "Logistic Regression", "ML2": "Random Forest", "ML3": "XGBoost"}
PROFILES = {"ML1": "standard", "ML2": "none", "ML3": "none"}
SCOPE = "generated_candidate_verification_only"


def verify_candidate_contract(root):
    raw = (root / "configs/data/protocol_a_binary_b_acquisition_candidate_v1.json").read_bytes()
    cfg = _strict_json(raw)
    expected = {"schema": "phase66-b-production-acquisition-candidate-v1", "status": "review_candidate_closed",
                "production_enabled": False, "operational_freeze_approved": False, "release_id": RELEASE,
                "operation": "representation_b_shared_fit", "folds": sorted(FOLD_HASHES), "profiles": PROFILES,
                "source_passes_per_fold": 2, "feature_partition": "inner_fit", "rows_per_chunk": CHUNK_SIZE,
                "minimum_headroom_bytes": MIN_HEADROOM, "resources": RESOURCES,
                "fallback_on_parity_failure": "stop_for_owner_review"}
    if any(_json_bytes(cfg[key]) != _json_bytes(value) for key, value in expected.items()):
        raise ValueError("candidate production contract policy differs")
    review_path = "reports/dataset/phase6/d072_followup_verification_v1/b_acquisition_review_manifest_v1.json"
    if cfg["review_plan"]["path"] != review_path:
        raise ValueError("candidate review plan path differs")
    review = (root / review_path).read_bytes().replace(b"\r\n", b"\n")
    if sha256(review) != cfg["review_plan"]["sha256_lf"]:
        raise ValueError("candidate review plan checksum differs")
    plan = _strict_json(review)
    if (plan["planned_artifact_profiles"] != PROFILES or plan["source_allowlist"] != list(SOURCE_ALLOWLIST)
            or plan["fit_resources"] != RESOURCES or plan["production_release_id"] is not None
            or plan["operational_freeze_approved"] is not False or plan["real_execution_enabled"] is not False
            or [(fold["manifest_sha256_lf"], fold["support_sha256_lf"]) for fold in plan["folds"]] != list(FOLD_HASHES.values())
            or (plan["d040_attack_threshold"], plan["core_experiments"], plan["optional_experiments"]) != (.5, 14, 2)):
        raise ValueError("candidate review plan differs from the frozen scope")


def open_production_replay(*_args, **_kwargs):
    """Closed before resolving, probing or reading any caller-supplied location."""
    raise PermissionError("production B acquisition is disabled before input or output access")


def load_production_artifact(*_args, **_kwargs):
    """A separate gate for a future independently authorized consumer."""
    raise PermissionError("production B artifact loading is disabled before artifact access")


class CandidateReplay(_BoundRows):
    """Exercise the bounded routing/replay on freshly generated, registered inputs only."""

    def __init__(self, root, contract, plan, support, chunk_size):
        super().__init__(require_fixture_root(root), contract, plan, support, chunk_size)

    def __call__(self):
        require_fixture_root(self.root)
        yield from super().__call__()
        require_fixture_root(self.root)


def fit_shared_generated(contract, plan, replay):
    """Two passes: estimate duration scale, then compute medians and standardization once."""
    if type(replay) is not CandidateReplay or replay.passes:
        raise ValueError("shared fit requires a new, generated candidate replay")
    return _fit_shared(contract, plan, replay)


def _fit_shared(contract, plan, replay, *, production=False):
    if {key: contract.profile(model) for key, model in MODELS.items()} != PROFILES:
        raise ValueError("candidate model profiles differ from D068")
    standard = _fit_bound_generated(contract, plan, MODELS["ML1"], replay)
    unscaled = {
        **standard["fit_state"], "scaler_kind": "none",
        "scaler_center": dict.fromkeys(contract.output_order, 0.0),
        "scaler_scale": dict.fromkeys(contract.output_order, 1.0),
        "scaler_statistics": {name: {"method": "none", "exact": True} for name in contract.output_order},
    }
    documents = {}
    for key in MODELS:
        model = MODELS[key]
        state = standard["fit_state"] if key == "ML1" else unscaled
        doc = {**standard, **_artifact_binding(contract, plan, model, replay.inventory, production=production),
               "fit_state": state, "fit_state_sha256": sha256(_json_bytes(state))}
        _validate_artifact(doc, contract, plan, model, replay.inventory, production=production)
        documents[key] = doc
    return documents


def bundle_binding(fold, plan, run_id, inventory, release, *, rows, chunk_size):
    if (fold not in FOLD_HASHES or plan.fold_id != f"coverage_priority_3fold-fold-{fold}"
            or not re.fullmatch(r"[a-zA-Z0-9_-]+", run_id)
            or not re.fullmatch(r"[0-9a-f]{64}", inventory) or not 510 <= rows <= 5000
            or not 1 <= chunk_size <= 20_000):
        raise ValueError("invalid candidate run, fold, source inventory or resource bounds")
    if (set(release) != {"release_id", "source_commit_sha", "archive_sha256", "manifest_sha256", "file_index_sha256"}
            or release["release_id"] != RELEASE
            or not re.fullmatch(r"[0-9a-f]{40}", release["source_commit_sha"])
            or not all(re.fullmatch(r"[0-9a-f]{64}", release[key]) for key in
                       ("archive_sha256", "manifest_sha256", "file_index_sha256"))):
        raise ValueError("candidate release identity is incomplete")
    manifest_sha, support_sha = FOLD_HASHES[fold]
    return {"schema": BUNDLE_SCHEMA, "scope": SCOPE, "release": release, "run_id": run_id,
            "fold_id": plan.fold_id, "manifest_sha256_lf": manifest_sha, "support_reference_sha256_lf": support_sha,
            "source_inventory_sha256": inventory, "source_rows": rows, "chunk_size": chunk_size,
            "shared_source_passes": 2, "production_enabled": False}


def _exclusive_write(path, payload):
    with path.open("xb") as stream:
        stream.write(payload)


def publish_generated(directory, binding, documents, contract, plan, support):
    """Publish a write-once bundle; consumers require the final marker and all members."""
    if binding["scope"] != SCOPE or binding["production_enabled"] is not False or documents.keys() != MODELS.keys():
        raise ValueError("invalid generated publication scope or artifact inventory")
    return _publish_member_bundle(directory, binding, documents, contract, plan, support)


def _publish_member_bundle(directory, binding, documents, contract, plan, support, *, production=False):
    if documents.keys() != MODELS.keys():
        raise ValueError("unexpected model inventory")
    for code, doc in documents.items():
        state, _ = _validate_artifact(doc, contract, plan, MODELS[code], binding["source_inventory_sha256"], production=production)
        if production and doc["software"] != binding["producer"]:
            raise ValueError("artifact producer versions differ from the production binding")
        verify_support_reference(state.eligibility_report, support, fold_id=plan.fold_id)
    directory.mkdir(exist_ok=False)
    hashes = {}
    for code, doc in documents.items():
        artifact = _save_new_artifact(directory / code, doc)
        for path in (artifact, artifact.with_suffix(".json.sha256")):
            hashes[path.relative_to(directory).as_posix()] = sha256(path.read_bytes())
    payload = _json_bytes({"binding": binding, "files": hashes})
    _exclusive_write(directory / "bundle.json", payload)
    pending = directory / ".complete.pending"
    _exclusive_write(pending, (sha256(payload) + "\n").encode("ascii"))
    pending.rename(directory / "COMPLETE")
    return sha256(payload)


def load_generated_bundle(directory, *, expected_digest, binding, contract, plan, support):
    """Validate all three members against independent expected run, fold and source bindings."""
    if binding["scope"] != SCOPE or binding["production_enabled"] is not False:
        raise PermissionError("only generated candidate artifacts are loadable")
    return _load_member_bundle(directory, expected_digest=expected_digest, binding=binding, contract=contract,
                               plan=plan, support=support)


def _load_member_bundle(directory, *, expected_digest, binding, contract, plan, support, production=False):
    directory = Path(directory)
    names = {f"{model}/preprocessing_b.json{suffix}" for model in MODELS for suffix in ("", ".sha256")}
    members = list(directory.rglob("*"))
    if (directory.is_symlink() or any(path.is_symlink() for path in members)
            or {p.relative_to(directory).as_posix() for p in members}
            != names | set(MODELS) | {"bundle.json", "COMPLETE"}
            or not all((directory / model).is_dir() for model in MODELS)
            or not all((directory / name).is_file() for name in names | {"bundle.json", "COMPLETE"})):
        raise ValueError("incomplete or unexpected candidate artifact tree")
    payload = (directory / "bundle.json").read_bytes()
    if sha256(payload) != expected_digest or (directory / "COMPLETE").read_bytes() != f"{expected_digest}\n".encode("ascii"):
        raise ValueError("candidate bundle or completion marker differs")
    bundle = _strict_json(payload)
    if set(bundle) != {"binding", "files"} or bundle["binding"] != binding or bundle["files"].keys() != names:
        raise ValueError("candidate fold, release, source or artifact inventory differs")
    results = {}
    for code, model in MODELS.items():
        name = f"{code}/preprocessing_b.json"
        raw = (directory / name).read_bytes()
        sidecar = (directory / f"{name}.sha256").read_bytes()
        if (sha256(raw) != bundle["files"][name] or sha256(sidecar) != bundle["files"][f"{name}.sha256"]
                or sidecar != f"{sha256(raw)}  preprocessing_b.json\n".encode("ascii")):
            raise ValueError(f"{code} artifact checksum differs")
        doc = _strict_json(raw)
        state, scale = _validate_artifact(doc, contract, plan, model, binding["source_inventory_sha256"], production=production)
        if production and doc["software"] != binding["producer"]:
            raise ValueError("artifact producer versions differ from the production binding")
        if state.eligibility_report["total_rows"] != binding["source_rows"]:
            raise ValueError("candidate artifact total rows differ")
        verify_support_reference(state.eligibility_report, support, fold_id=plan.fold_id)
        results[code] = (state, scale)
    return results
