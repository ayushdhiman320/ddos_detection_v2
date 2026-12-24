"""Validate proposed CPU learner waves without reading real inputs or dispatching jobs."""
from .learner_approval import learner_binding, verify_learner_grant, verify_production_acceptance

MAX_CONCURRENT_UNITS = 2


def _review_units(root, units):
    keys = set()
    paths = []
    sources = []
    releases = set()
    fits = {}
    resolved = []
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
        resolved.append({"model": key[0], "fold_id": key[1], "run_id": binding["run_id"],
                         "cpus": resource["cpus"], "ram_gib": resource["ram_gib"],
                         "walltime": resource["walltime"]})
    if any(p == s or p.startswith(s + "/") or s.startswith(p + "/") for p in paths for s in sources):
        raise ValueError("learner output overlaps a wave source directory")
    if len(releases) != 1:
        raise ValueError("one common learner release is required")
    return resolved


def _capacity(cpus, ram_gib):
    if type(cpus) is not int or type(ram_gib) is not int or min(cpus, ram_gib) <= 0:
        raise ValueError("CPU learner wave lacks resource bounds")


def _usage(units):
    return {"cpus": sum(unit["cpus"] for unit in units), "ram_gib": sum(unit["ram_gib"] for unit in units), "gpus": 0}


def review_learner_wave(root, units, *, available_cpus, available_ram_gib):
    """Rebuild each context, verify both records and check aggregate capacity."""
    _capacity(available_cpus, available_ram_gib)
    if not 1 <= len(units) <= MAX_CONCURRENT_UNITS:
        raise ValueError("CPU learner wave exceeds current policy")
    resolved = _review_units(root, units)
    usage = _usage(resolved)
    if usage["cpus"] > available_cpus or usage["ram_gib"] > available_ram_gib:
        raise ValueError("insufficient CPU-wave capacity")
    return {"scope": "learner_wave_review_only",
            "units": [{"model": u["model"], "fold_id": u["fold_id"]}
                      for u in sorted(resolved, key=lambda item: (item["model"], item["fold_id"]))],
            "requested": usage, "dispatch_enabled": False}


def plan_learner_waves(root, units, *, available_cpus, available_ram_gib):
    """Review all units once, then assemble bounded waves in the supplied priority order."""
    _capacity(available_cpus, available_ram_gib)
    if not 1 <= len(units) <= 9:
        raise ValueError("review requires between one and nine independent model/fold units")
    resolved = _review_units(root, units)
    waves, current = [], []
    for unit in resolved:
        if unit["cpus"] > available_cpus or unit["ram_gib"] > available_ram_gib:
            raise ValueError("an individual learner exceeds the available capacity")
        combined = _usage([*current, unit])
        if (len(current) == MAX_CONCURRENT_UNITS or combined["cpus"] > available_cpus
                or combined["ram_gib"] > available_ram_gib):
            waves.append({"units": current, "requested": _usage(current)})
            current = []
        current.append(unit)
    waves.append({"units": current, "requested": _usage(current)})
    return {"scope": "learner_batch_review_only", "waves": waves, "dispatch_enabled": False}
