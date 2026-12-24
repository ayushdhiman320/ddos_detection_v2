"""Preparation-only taxonomy evidence and generated Protocol B block checks."""
import csv
from collections import Counter
from dataclasses import dataclass
from io import StringIO
from pathlib import Path

from .phase66_representation import sha256

EVIDENCE_PATH = "reports/dataset/phase4/taxonomy_label_inventory.csv"
EVIDENCE_SHA = "57d3e0b58e542fbf82ea729546f3daba61610666f84443ef5ba4918a16480837"
PARTITIONS = ("fit", "validation", "test")


def refuse_protocol_b(*_args, **_kwargs):
    raise PermissionError("Protocol B real source routing, fitting and scoring remain inactive")


def taxonomy_review():
    """Use the pinned published label inventory, with November support only."""
    root = Path(__file__).resolve().parents[3]
    payload = (root / EVIDENCE_PATH).read_bytes().replace(b"\r\n", b"\n")
    if sha256(payload) != EVIDENCE_SHA:
        raise ValueError("authorized taxonomy aggregate identity differs")
    labels = {}
    for row in csv.DictReader(StringIO(payload.decode("utf-8-sig"), newline="")):
        label = row["raw_label"]
        observed = row["count_CSV-03-11"]
        december = row["count_CSV-01-12"]
        if (not label or label in labels or not (observed.isdecimal() or observed == "not observed")
                or not (december.isdecimal() or december == "not observed")):
            raise ValueError("invalid label or November support in taxonomy inventory")
        labels[label] = {"november_group_rows": int(observed) if observed.isdecimal() else 0,
                         "recorded_december_group_presence": december.isdecimal() and int(december) > 0,
                         "candidate_label": row["candidate_canonical_label"],
                         "candidate_family": row["candidate_mechanism_family"],
                         "unresolved": row["unresolved_issues"],
                         "approved_mapping": None}
    return {"scope": "authorized_aggregate_preparation_only", "source": EVIDENCE_PATH, "source_sha256_lf": EVIDENCE_SHA,
            "support_scope": "November capture group aggregate, not a fit split", "raw_labels": labels,
            "absent_in_november_group": sorted(k for k, v in labels.items() if not v["november_group_rows"]),
            "recorded_december_only_labels": sorted(k for k, v in labels.items() if not v["november_group_rows"]
                                                   and v["recorded_december_group_presence"]),
            "retained_distinct_leaves_pending_review": ["DrDoS_UDP", "UDP"],
            "candidate_aliases": [["DrDoS_LDAP", "LDAP"], ["DrDoS_MSSQL", "MSSQL"],
                                  ["DrDoS_NetBIOS", "NetBIOS"], ["UDP-lag", "UDPLag"]],
            "webddos": {"binary": "ATTACK", "closed_set": "provisional_exclusion", "unknown_evaluation": "candidate"},
            "protocol_b_active": False}


def write_provisional_mapping(path):
    evidence = taxonomy_review()
    fields = ["raw_label", "november_group_rows", "recorded_december_group_presence", "candidate_label",
              "candidate_family", "unresolved", "approval_status", "source_sha256_lf"]
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for label, info in evidence["raw_labels"].items():
            writer.writerow({"raw_label": label, **{key: info[key] for key in fields if key in info},
                             "approval_status": "provisional", "source_sha256_lf": EVIDENCE_SHA})


def review_november_development_feasibility():
    """Quantify coverage constraints from the pinned aggregate without choosing a taxonomy or split."""
    evidence = taxonomy_review()
    observed = evidence["raw_labels"]
    provisional_aliases = evidence["candidate_aliases"]
    missing_raw = set(evidence["recorded_december_only_labels"])
    potentially_covered = {old for old, candidate in provisional_aliases if old in missing_raw
                           and observed[candidate]["november_group_rows"] > 0}
    return {"scope": "published_capture_group_aggregate_only", "source_sha256_lf": evidence["source_sha256_lf"],
            "november_observed_raw_labels": sorted(k for k, v in observed.items() if v["november_group_rows"]),
            "december_only_raw_labels": sorted(missing_raw), "unapproved_alias_coverage": sorted(potentially_covered),
            "still_missing_if_all_four_aliases_approved": sorted(missing_raw - potentially_covered),
            "independent_holdout_established": False, "capture_block_coverage_established": False,
            "protocol_b_active": False}


@dataclass(frozen=True)
class GeneratedCaptureBlock:
    block_id: str
    capture: str
    start: int
    stop: int
    partition: str
    raw_label_counts: dict


def review_generated_blocks(blocks, *, expected_labels):
    """Check half-open partition separation and supervised coverage without assigning a split."""
    expected = set(expected_labels)
    if not expected or any(not isinstance(label, str) or not label for label in expected):
        raise ValueError("declare a generated supervised label inventory")
    identifiers = set()
    counts = {part: Counter() for part in PARTITIONS}
    previous_by_capture = {}
    for block in sorted(blocks, key=lambda item: (item.capture, item.start, item.stop, item.block_id)):
        if (not block.block_id or block.block_id in identifiers or not block.capture or type(block.start) is not int
                or type(block.stop) is not int or block.start >= block.stop or block.partition not in PARTITIONS
                or not block.raw_label_counts or any(not isinstance(label, str) or not label or type(n) is not int or n <= 0
                                                      for label, n in block.raw_label_counts.items())):
            raise ValueError("invalid generated capture block")
        if block.capture in previous_by_capture and block.start < previous_by_capture[block.capture]:
            raise ValueError("overlapping blocks in the same capture")
        identifiers.add(block.block_id)
        previous_by_capture[block.capture] = block.stop
        counts[block.partition].update(block.raw_label_counts)
    missing = {part: sorted(expected - total.keys()) for part, total in counts.items()}
    return {"scope": "generated_block_verification_only", "protocol_b_active": False,
            "raw_support": {part: dict(sorted(total.items())) for part, total in counts.items()},
            "missing_supervised_labels": missing,
            "unmapped_raw_labels": sorted(set().union(*(total.keys() for total in counts.values())) - expected),
            "empty_partitions": [part for part, total in counts.items() if not total],
            "generated_fit_coverage_met": not missing["fit"]}


def review_generated_holdout(blocks, *, expected_labels, holdout_captures):
    """Exercise a proposed capture-level independent holdout without activating Protocol B."""
    held_out = frozenset(holdout_captures)
    if not held_out or any(not isinstance(capture, str) or not capture for capture in held_out):
        raise ValueError("declare an independent generated holdout inventory")
    records = tuple(blocks)
    review = review_generated_blocks(records, expected_labels=expected_labels)
    test_captures = {block.capture for block in records if block.partition == "test"}
    if test_captures != held_out or any(block.capture in held_out for block in records if block.partition != "test"):
        raise ValueError("held-out capture entered development or test inventory differs")
    return {**review, "held_out_captures": sorted(held_out), "capture_holdout_disjoint": True}


def review_generated_leaf_coverage(blocks, *, raw_to_leaf, expected_leaves, holdout_captures):
    """Review explicit candidate aliases after capture isolation, preserving raw support."""
    leaves = frozenset(expected_leaves)
    if not leaves or any(not isinstance(leaf, str) or not leaf for leaf in leaves):
        raise ValueError("declare proposed generated leaves")
    if not raw_to_leaf or any(not isinstance(raw, str) or not raw or (leaf is not None and leaf not in leaves)
                              for raw, leaf in raw_to_leaf.items()):
        raise ValueError("invalid explicit candidate mapping")
    review = review_generated_holdout(blocks, expected_labels=raw_to_leaf, holdout_captures=holdout_captures)
    tables = {}
    for partition, raw_support in review["raw_support"].items():
        counts = Counter()
        excluded = 0
        unresolved = []
        for raw, n in raw_support.items():
            if raw not in raw_to_leaf:
                unresolved.append(raw)
            elif raw_to_leaf[raw] is None:
                excluded += n
            else:
                counts[raw_to_leaf[raw]] += n
        tables[partition] = {"leaf_support": dict(sorted(counts.items())), "missing_leaves": sorted(leaves - counts.keys()),
                             "unresolved_raw_labels": sorted(unresolved),
                             "unresolved_rows": sum(raw_support[label] for label in unresolved),
                             "explicitly_out_of_scope_rows": excluded, "raw_rows": sum(raw_support.values()),
                             "supervised_rows": sum(counts.values())}
    fit = tables["fit"]
    return {"scope": "generated_taxonomy_holdout_review_only", "protocol_b_active": False,
            "capture_holdout_disjoint": True, "raw_support": review["raw_support"], "partitions": tables,
            "fit_leaf_coverage_complete": not fit["missing_leaves"] and not fit["unresolved_raw_labels"],
            "leaves_absent_from_independent_test": tables["test"]["missing_leaves"]}
