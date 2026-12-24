"""Validate proposed CPU learner waves without reading real inputs or dispatching jobs."""
from collections import Counter

from .learner_approval import learner_binding, verify_learner_grant, verify_production_acceptance

MAX_CONCURRENT_UNITS = 2


def review_learner_wave(root, units, *, available_cpus, available_ram_gib):
    """Rebuild each context, verify its two distinct records and check aggregate capacity."""
    if (not 1 <= len(units) <= MAX_CONCURRENT_UNITS or type(available_cpus) is not int
            or type(available_ram_gib) is not int or min(available_cpus, available_ram_gib) <= 0):
        raise ValueError("CPU learner wave exceeds current policy or lacks resource bounds")
    usages = Counter()
    keys = set()
    paths = []
    sources = []
    releases = set()
    fits = {}
    for unit in units:
        binding = learner_binding(root, **unit["request"])
        production_sha = verify_production_acceptance(*unit["production_acceptance"], binding)
        grant_sha = verify_learner_grant(*unit["learner_grant"], binding)
        if production_sha == grant_sha:
            raise PermissionError("acquisition acceptance and learner authority must be separate")
        key = (binding["model"], binding["fold_id"])
        leaf = binding["output_dir"]
        if key in keys or any(leaf == p or leaf.startswith(p + "/") or p.startswith(leaf + "/") for p in paths):
            raise ValueError("duplicate learner unit or overlapping output claims")
        fold = binding["fold_id"]
        shared = binding["preprocessing"]
        identity = (binding["source_root"], shared["bundle_sha256"], shared["source_inventory_sha256"],
                    shared["acquisition_approval_sha256"])
        if fold in fits and fits[fold] != identity:
            raise ValueError("model peers in a fold must use the same accepted acquisition")
        fits[fold] = identity
        keys.add(key)
        paths.append(leaf)
        sources.append(binding["source_root"])
        releases.add(binding["learner_release"]["archive_sha256"])
        resource = binding["model_preset"]["resources"]
        if resource["gpus"] != 0:
            raise ValueError("CPU learner waves cannot include GPU work")
        usages.update(cpus=resource["cpus"], ram_gib=resource["ram_gib"])
    if any(p == s or p.startswith(s + "/") or s.startswith(p + "/") for p in paths for s in sources):
        raise ValueError("learner output overlaps a wave source directory")
    if len(releases) != 1 or usages["cpus"] > available_cpus or usages["ram_gib"] > available_ram_gib:
        raise ValueError("mixed learner releases or insufficient CPU-wave capacity")
    return {"scope": "learner_wave_review_only", "units": [{"model": m, "fold_id": f} for m, f in sorted(keys)],
            "requested": {**usages, "gpus": 0}, "dispatch_enabled": False}
