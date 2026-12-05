"""Build the data-free Phase 6.2 semantic inventory from approved config.

Reads the Protocol A configuration only. It does not open dataset CSVs.
Refuses to overwrite the default inventory unless --force is supplied.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "reports/dataset/phase6/feature_semantics_availability_inventory_v1.csv"
URL = {
    "dataset": "https://www.unb.ca/cic/datasets/ddos-2019.html",
    "readme": "https://github.com/ahlashkari/CICFlowMeter/blob/master/ReadMe.txt",
    "basic": "https://github.com/ahlashkari/CICFlowMeter/blob/master/src/main/java/cic/cs/unb/ca/jnetpcap/BasicFlow.java",
    "schema": "https://github.com/ahlashkari/CICFlowMeter/blob/master/src/main/java/cic/cs/unb/ca/jnetpcap/FlowFeature.java",
    "window_issue": "https://github.com/ahlashkari/CICFlowMeter/issues/21",
}
PROJECT_EVIDENCE = [
    "reports/dataset/phase3/eda_binary_train_20261128_001/feature_decision_table.csv",
    "reports/dataset/phase3/eda_binary_train_20261128_001/EDA_INTERPRETATION.md",
    "reports/dataset/phase5/causal_review_20261203/feature_availability_inventory.csv",
    "CAUSAL_PREDICTION_CONTRACT.md",
    "reports/dataset/phase5/PHASE5_PREPROCESSING_FINAL_REPORT_20261205.md",
    "reports/figures/data/20261205_three_fold_comparison_007/fold_feature_parameters.csv",
    "configs/data/protocol_a_binary.json",
]

GROUPS = {
    "flow_key": {"Source Port", "Destination Port", "Protocol"},
    "volume": {"Flow Duration", "Total Fwd Packets", "Total Backward Packets",
               "Total Length of Fwd Packets", "Total Length of Bwd Packets"},
    "length": {"Fwd Packet Length Max", "Fwd Packet Length Min", "Fwd Packet Length Mean",
               "Fwd Packet Length Std", "Bwd Packet Length Max", "Bwd Packet Length Min",
               "Bwd Packet Length Mean", "Bwd Packet Length Std", "Min Packet Length",
               "Max Packet Length", "Packet Length Mean", "Packet Length Std",
               "Packet Length Variance"},
    "rates": {"Flow Bytes/s", "Flow Packets/s", "Fwd Packets/s", "Bwd Packets/s"},
    "iat": {"Flow IAT Mean", "Flow IAT Std", "Flow IAT Max", "Flow IAT Min",
            "Fwd IAT Total", "Fwd IAT Mean", "Fwd IAT Std", "Fwd IAT Max", "Fwd IAT Min",
            "Bwd IAT Total", "Bwd IAT Mean", "Bwd IAT Std", "Bwd IAT Max", "Bwd IAT Min"},
    "flags": {"Fwd PSH Flags", "SYN Flag Count", "RST Flag Count", "ACK Flag Count",
              "URG Flag Count", "CWE Flag Count"},
    "header": {"Bwd Header Length"},
    "derived": {"Down/Up Ratio", "Average Packet Size", "Avg Fwd Segment Size",
                "Avg Bwd Segment Size"},
    "subflow": {"Subflow Fwd Packets", "Subflow Fwd Bytes",
                "Subflow Bwd Packets", "Subflow Bwd Bytes"},
    "window": {"Init_Win_bytes_forward", "Init_Win_bytes_backward"},
    "payload_count": {"act_data_pkt_fwd"},
    "active_idle": {"Active Mean", "Active Std", "Active Max", "Active Min",
                    "Idle Mean", "Idle Std", "Idle Max", "Idle Min"},
    "inbound": {"Inbound"},
}
CATEGORY = {
    "flow_key": "Flow key: ports and protocol", "volume": "Flow duration and traffic volume",
    "length": "Packet-length statistics", "rates": "Flow and directional packet rates",
    "iat": "Inter-arrival-time statistics", "flags": "TCP flag observations",
    "header": "Header-length statistic", "derived": "Directional ratios and aggregate sizes",
    "subflow": "Subflow summaries", "window": "Initial TCP window fields",
    "payload_count": "Forward payload activity count", "active_idle": "Active and idle periods",
    "inbound": "Capture direction indicator",
}
FIELDS = [
    "feature_index", "exact_feature_name", "feature_category", "behavioral_interpretation",
    "mathematical_definition_where_supported", "units", "directionality", "statistical_type",
    "expected_valid_range_where_supported", "known_missingness_behavior", "known_sentinel_behavior",
    "zero_denominator_behavior", "approved_baseline_cleaning_rule", "earliest_plausible_observation_time",
    "completed_flow_export_availability", "historical_exporter_verification_status",
    "deployment_availability_status", "potential_scenario_capture_shortcut_risk",
    "potential_algebraic_redundancy_hypothesis", "candidate_transformation_eligibility",
    "proposed_MI_estimator_treatment", "evidence_source", "confidence_level", "unresolved_questions",
]


def group(name: str) -> str:
    return next(key for key, values in GROUPS.items() if name in values)


def direction(name: str) -> str:
    if name in {"Source Port", "Destination Port", "Protocol"}:
        return "Flow-key identity; historical endpoint/orientation rule unverified"
    if name == "Inbound":
        return "Capture/interface direction; convention unresolved"
    if name in {"Fwd PSH Flags", "Total Fwd Packets", "Total Length of Fwd Packets",
                "Fwd Packets/s", "Avg Fwd Segment Size", "Subflow Fwd Packets",
                "Subflow Fwd Bytes", "Init_Win_bytes_forward", "act_data_pkt_fwd"} or name.startswith("Fwd "):
        return "Forward relative to exporter flow key; historical endpoint-selection rule unverified"
    if name in {"Total Backward Packets", "Total Length of Bwd Packets", "Bwd Packets/s",
                "Avg Bwd Segment Size", "Subflow Bwd Packets", "Subflow Bwd Bytes",
                "Init_Win_bytes_backward"} or name.startswith("Bwd "):
        return "Backward/reverse relative to exporter flow key; historical endpoint-selection rule unverified"
    if name in {"SYN Flag Count", "RST Flag Count", "ACK Flag Count", "URG Flag Count", "CWE Flag Count"}:
        return "Whole flow; directionless in the column name"
    if name.startswith(("Active ", "Idle ")):
        return "Flow-level period sequence; direction not applicable"
    return "Whole bidirectional flow unless the feature name specifies direction"


def formula(name: str) -> str:
    summaries = {"Max": "maximum", "Min": "minimum", "Mean": "mean", "Std": "standard deviation"}
    if name in {"Source Port", "Destination Port"}:
        return "Port value of a flow-key endpoint; exact historical orientation and packet-selection rule unknown."
    if name == "Protocol":
        return "IP protocol identity/code associated with the flow key; unsupported-protocol handling unknown."
    if name == "Flow Duration":
        return "Current public source: last-seen packet timestamp minus flow start; public README describes duration in microseconds."
    if name == "Total Fwd Packets":
        return "Count of packets assigned to the forward direction."
    if name == "Total Backward Packets":
        return "Count of packets assigned to the backward direction."
    if name.startswith("Total Length of "):
        return "Current public source sums per-packet payload-byte counters in this direction; historical byte layer is unverified."
    for prefix in ("Fwd Packet Length ", "Bwd Packet Length "):
        if name.startswith(prefix):
            stat = name[len(prefix):]
            return f"Current public source applies {summaries.get(stat, 'the named summary statistic')} to packet byte/payload observations in that direction; historical byte layer and Std convention are unverified."
    if name in {"Min Packet Length", "Max Packet Length", "Packet Length Mean",
                "Packet Length Std", "Packet Length Variance"}:
        stat = name.replace("Packet Length ", "").lower()
        return f"Current public source computes {stat} over flow packet-length observations; source uses payload-byte counters, but historical byte layer/variance convention is unverified."
    if name == "Flow Bytes/s":
        return "Flow byte total / (Flow Duration in seconds); current public dump has no explicit zero-duration guard."
    if name == "Flow Packets/s":
        return "Flow packet count / (Flow Duration in seconds); current public dump has no explicit zero-duration guard."
    if name in {"Fwd Packets/s", "Bwd Packets/s"}:
        return "Directional packet count / total flow duration in seconds; inspected public source returns 0 for nonpositive duration."
    if name.startswith("Flow IAT "):
        return f"{name.removeprefix('Flow IAT ')} of gaps between successive whole-flow packet timestamps in current public source."
    if name.startswith("Fwd IAT "):
        return f"{name.removeprefix('Fwd IAT ')} of gaps between successive forward packet timestamps; current source emits 0 with fewer than two packets."
    if name.startswith("Bwd IAT "):
        return f"{name.removeprefix('Bwd IAT ')} of gaps between successive backward packet timestamps; current source emits 0 with fewer than two packets."
    if name == "Fwd PSH Flags":
        return "Current public source counts forward packets carrying PSH; historical count-versus-indicator convention unverified."
    if name == "Bwd Header Length":
        return "Current public source accumulates header-byte values in backward direction; byte layer and historical negative-value cause unknown."
    if name in {"SYN Flag Count", "RST Flag Count", "ACK Flag Count", "URG Flag Count"}:
        flag = name.split()[0]
        return f"Current public source counts flow packets whose {flag} TCP flag is set; non-TCP/historical handling unknown."
    if name == "CWE Flag Count":
        return "Dataset says CWE; inspected source says CWR. CWR flag count is plausible, spelling equivalence unverified."
    if name == "Down/Up Ratio":
        return "Current public source: backward packet count / forward packet count if forward count > 0, else 0."
    if name == "Average Packet Size":
        return "Current public source: packet-length sum / total packet count if count > 0, else 0."
    if name == "Avg Fwd Segment Size":
        return "Current public source: forward byte/payload sum / forward packet count; equals its Fwd Packet Length Mean there."
    if name == "Avg Bwd Segment Size":
        return "Current public source: backward byte/payload sum / backward packet count; equals its Bwd Packet Length Mean there."
    if name.startswith("Subflow Fwd "):
        return "Current public source divides directional flow packet/byte total by detected subflow count; returns 0 if count is absent."
    if name.startswith("Subflow Bwd "):
        return "Current public source divides directional flow packet/byte total by detected subflow count; returns 0 if count is absent."
    if name.startswith("Init_Win_bytes_"):
        return "Plausibly first observed TCP window field in named direction; current code defaults to 0; historical -1 convention is unresolved."
    if name == "act_data_pkt_fwd":
        return "Inspected current source counts forward packets with at least one payload byte."
    if name.startswith("Active "):
        return f"{name.removeprefix('Active ')} summary of exporter-defined active-period durations; threshold is configuration-dependent."
    if name.startswith("Idle "):
        return f"{name.removeprefix('Idle ')} summary of exporter-defined idle-period durations; timeout is configuration-dependent."
    return "No supported formula found in inspected official feature list/source; treat meaning as unresolved."


def row(name: str, i: int) -> dict[str, str | int]:
    g = group(name)
    category = CATEGORY[g]
    if g == "flow_key":
        behavior = {
            "Source Port": "Transport source-port identity for the flow key; nominal, not magnitude.",
            "Destination Port": "Transport destination-port identity for the flow key; nominal, not magnitude.",
            "Protocol": "IP protocol identity/code for the flow; nominal, not ordered numeric magnitude.",
        }[name]
        earliest = "Potentially after first packet establishes flow key; exact historical orientation policy unknown."
        availability = "Potentially observable before flow closure; model invocation remains after completed-record export under project contract."
        deployment = "Unverified; exact exporter parity, direction convention and field encoding required."
    elif g == "inbound":
        behavior = "Dataset-provided Inbound field may represent capture direction; exact semantics are not established."
        earliest = "Unknown until dataset exporter and capture-direction convention are identified."
        availability = "Unknown; field not found in inspected official README/feature enum."
        deployment = "Unverified; requires exact deployed capture/interface direction definition."
    else:
        behavior = {
            "volume": "Flow lifetime or directional packet/byte volume; final aggregate depends on packets through flow closure.",
            "length": "Packet-size distribution summary for whole flow or named direction.",
            "rates": "Whole-flow or directional throughput per second; denominator is flow duration.",
            "iat": "Inter-arrival-time summary describes packet spacing and variability.",
            "flags": "Packet flag observations; current source suggests counts, with TCP applicability.",
            "header": "Backward-direction accumulated header-byte statistic.",
            "derived": "Directional ratio or average-size statistic derived from packet/byte observations.",
            "subflow": "Directional packet/byte quantity normalized by extractor-defined subflow segmentation.",
            "window": "Initial TCP window observation in named direction; -1 remains a provisional sentinel.",
            "payload_count": "Count of forward packets with nonzero data payload in inspected source.",
            "active_idle": "Summary of extractor-defined active or idle time periods.",
        }[g]
        earliest = "Final value after required packets, flow closure/finalization, and export; dataset does not record export-availability time."
        availability = "Completed-flow record only under project contract; exact historical export timing unverified."
        deployment = "No deployed-extractor parity or publication-time evidence."

    if name in {"Source Port", "Destination Port"}:
        units, stype, valid = "port identity (dimensionless category)", "nominal categorical encoded as integer", "0–65535 by port-domain convention; validate actual encoding"
    elif name == "Protocol":
        units, stype, valid = "IP protocol code", "nominal categorical encoded as integer", "0–255 IP protocol field convention"
    elif name == "Flow Duration":
        units, stype, valid = "microseconds per public docs/current source", "continuous numeric duration", "finite >=0 expected; valid zero duration retained"
    elif g == "rates":
        units, stype, valid = ("bytes/s" if name == "Flow Bytes/s" else "packets/s"), "continuous nonnegative rate", "finite >=0 when duration > 0; zero-duration behavior is source-dependent"
    elif g == "iat" or g == "active_idle":
        units, stype, valid = "microseconds plausible; historical unit unverified", "continuous numeric time statistic", "finite >=0 expected; insufficient-support defaults may be zero"
    elif g == "flags" or g in {"volume", "subflow", "payload_count", "header"}:
        units, stype, valid = "packet/flag count" if g in {"flags", "volume", "subflow", "payload_count"} else "bytes", "discrete numeric count" if g in {"flags", "volume", "subflow", "payload_count"} else "discrete numeric total", "expected >=0; historical edge behavior unknown"
    elif g == "window":
        units, stype, valid = "TCP window field (unitless byte-window convention)", "discrete numeric field with sentinel", "0–65535 plausible for raw TCP window; -1 observed sentinel retained"
    elif g == "inbound":
        units, stype, valid = "unknown", "type unresolved; likely categorical/binary", "unknown; do not assume {0,1}"
    elif name == "Down/Up Ratio":
        units, stype, valid = "dimensionless ratio", "continuous numeric ratio", "expected >=0; source-specific zero-denominator fallback"
    elif g == "length" or name.startswith("Avg "):
        units, stype, valid = "bytes or payload bytes; historical layer unresolved", "continuous numeric statistic", "expected finite >=0 for valid measurements"
    else:
        units, stype, valid = "numeric; exact scale from exporter definition", "continuous numeric statistic", "unknown"

    if name in {"Flow Bytes/s", "Flow Packets/s"}:
        missing = "Phase 3 observed undefined/nonfinite values at zero duration; approved handling maps to NaN and keeps rows."
        denominator = "Flow Duration; zero denominator was undefined in saved Phase 3 data. Approved special handling applies only to these two fields."
        cleaning = "Approved: undefined/nonfinite/missing -> NaN; keep row and valid zero duration; fit-only median imputation."
    elif name in {"Fwd Packets/s", "Bwd Packets/s"}:
        missing = "No fold-specific missingness/zero-duration audit saved; generic nonfinite handling applies."
        denominator = "Flow Duration; inspected public source emits 0 for duration <=0, but historical behavior is unverified; no special cleaning rule."
        cleaning = "Generic nonfinite -> missing and fit-only imputation only; do not silently extend the special Flow rate rule."
    elif name == "Bwd Header Length":
        missing = "Phase 3 found negative values; approved cleaner masks negative to missing."
        denominator = "No ratio denominator."
        cleaning = "Approved: negative -> NaN, then fit-only median imputation; generic nonfinite handling."
    elif g == "window":
        missing = "Feature-specific missingness not resolved; generic nonfinite handling."
        denominator = "No ratio denominator."
        cleaning = "Approved: preserve -1; generic nonfinite handling; median-impute only actual missing values, fit-only."
    else:
        missing = "Feature-specific missingness not established here; generic nonfinite -> missing and nonnumeric -> missing/count."
        denominator = "No denominator identified; if summary support is insufficient, current exporter may emit 0, but historical behavior is unverified."
        cleaning = "Approved generic nonfinite/nonnumeric handling; fit-only median imputation; no clipping."

    if g == "window":
        sentinel = "-1 is preserved; observed Phase 3; plausible historical unavailable/default sentinel, not confirmed for CIC-DDoS2019 build."
    else:
        sentinel = "No feature-specific sentinel established in saved reports."

    if g == "flow_key":
        risk = "High shortcut hypothesis: service, attack recipe, lab host or capture scenario could be encoded; not proof of leakage."
        redundancy = "Nominal values; integer correlation is meaningless. May proxy service/protocol and capture context."
        mi = "Nominal discrete MI, never numeric order. Protocol is low-cardinality; ports are high-cardinality and require fit-only level pooling/top-level cap."
    elif g == "inbound":
        risk = "Potential capture-interface direction/lab-layout shortcut; semantics unknown."
        redundancy = "No algebraic relation established; possible relation to flow orientation/source/destination context."
        mi = "Do not include until encoding and semantics are verified."
    elif g == "window":
        risk = "Possible OS/TCP-stack, protocol-applicability or exporter-version shortcut; retain -1 and inspect separately."
        redundancy = "No algebraic duplicate established."
        mi = "Discrete numeric; retain -1 as an observed value for baseline MI; no sentinel indicator."
    elif g == "length":
        risk = "Packet generator, capture point or scenario may shape size signatures."
        redundancy = "Potential redundancy among min/max/mean/std/variance, sums, and segment means; current source equates directional segment means with directional packet means."
        mi = "Continuous summaries use fit-only quantile bins; do not interpret packet size as categorical identity."
    elif g == "iat":
        risk = "Traffic-generator timing and capture clock/resolution may be reflected."
        redundancy = "Potential relationships among IAT totals, means, counts, extrema and dispersion; not a measured correlation."
        mi = "Continuous numeric; fit-only quantile bins, max 16, for proposed pure-NumPy estimator."
    elif g == "flags":
        risk = "TCP attack recipe and non-TCP applicability can create scenario-specific signal."
        redundancy = "Counts co-vary and are bounded by packet support; not an observed redundancy result."
        mi = "Discrete counts; preserve small cardinality (<=32 levels); otherwise use fit-only capped quantile bins."
    elif g == "rates":
        risk = "May encode attack intensity, duration and zero-duration/exporter behavior."
        redundancy = "Potential formula relation with duration, packet/byte totals and directional counts."
        mi = "Continuous numeric rates; quantile bins after approved cleaning/imputation semantics; do not turn missingness into a new feature."
    elif g in {"volume", "subflow", "derived"}:
        risk = "May encode generator volume or collection scenario."
        redundancy = "Potential arithmetic relationship with packet counts, byte totals, ratios, and exporter-specific subflow counts."
        mi = "Counts use ordered fit-only quantile bins; ratios/sizes use fit-only quantile bins."
    elif g == "active_idle":
        risk = "Activity timeout/capture conditions may proxy extractor configuration or scenario."
        redundancy = "Potential relation to duration/IAT and other activity summaries; no occupancy claim."
        mi = "Continuous numeric; fit-only quantile bins."
    else:
        risk = "Possible capture/exporter/attack-generator signature; hypothesis only."
        redundancy = "No measured redundancy result; investigate from approved fit-only evidence."
        mi = "Discrete/count if small cardinality, else fit-only quantile binning."

    candidates = []
    if g in {"volume", "length", "rates", "iat", "header", "active_idle"}:
        candidates.append("High-priority log1p(x/s_fold) candidate only for selected nonnegative heavy-tailed values; s_fold is positive-value median fitted on that fold's fit only; not approved/implemented.")
    if name in {"Total Fwd Packets", "Total Backward Packets", "Total Length of Fwd Packets", "Total Length of Bwd Packets"}:
        candidates.append("High-priority directional share candidate forward/(forward+backward); missing/zero total -> NaN, no epsilon; not approved/implemented.")
    if name in {"Fwd Packet Length Mean", "Bwd Packet Length Mean"}:
        candidates.append("Medium-priority normalized directional packet-size asymmetry; missing or zero denominator -> NaN; not approved/implemented.")
    if name in {"Flow IAT Mean", "Flow IAT Std", "Fwd IAT Mean", "Fwd IAT Std", "Bwd IAT Mean", "Bwd IAT Std"}:
        candidates.append("Medium-priority same-scope IAT coefficient of variation; mean must be >0, otherwise NaN; not approved/implemented.")
    if g == "window":
        candidates.append("Deferred sentinel-indicator concept; do not construct pending exporter evidence and separate approval.")
    candidate = " ".join(candidates) if candidates else "No new feature candidate specified; retain this baseline input; no change approved."

    mi = mi + " Proposed MI core: pure-NumPy binned plug-in estimator (nats), max 16 quantile bins for continuous/high-cardinality numerics; discrete categories preserved for low-cardinality values; see Phase 6.3 specification."
    evidence = [URL["dataset"], URL["readme"], URL["basic"], URL["schema"], *PROJECT_EVIDENCE]
    if g == "window":
        evidence.append(URL["window_issue"])
    confidence = ("High for type/contract; low for historical semantics" if g in {"flow_key", "inbound"}
                  else "Medium for current-source interpretation; low for exact historical V3 semantics")
    history = ("CIC-DDoS2019 page identifies CICFlowMeter-V3; exact commit/build/config is not pinned. Inspected official repo master banner identifies V4.0; its code is comparison evidence only.")
    unresolved = "Identify exact CICFlowMeter-V3 build, commit and configuration used for these CSVs; verify field schema and exact feature-export availability time."
    if g == "rates":
        unresolved += " Confirm all four formulas and zero-duration outputs; approved special cleaning covers Flow Bytes/s and Flow Packets/s only."
    if g == "window":
        unresolved += " Confirm -1 meaning and protocol applicability in the historical exporter; leave value unchanged."
    if g == "inbound":
        unresolved += " Identify who added this field, the meaning/reference direction, encoding and deployment capture requirement."
    if name == "CWE Flag Count":
        unresolved += " Resolve dataset CWE versus current-source CWR spelling."
    if g == "flags":
        unresolved += " Verify count versus indicator behavior and handling of non-TCP rows."
    if g in {"length", "volume", "subflow", "header", "derived"}:
        unresolved += " Confirm byte layer, direction convention, formulas and fallback values."
    if g in {"iat", "active_idle"}:
        unresolved += " Confirm timestamp units/precision, statistic convention, low-packet fallback, and activity thresholds."

    return {
        "feature_index": i, "exact_feature_name": name, "feature_category": category,
        "behavioral_interpretation": behavior, "mathematical_definition_where_supported": formula(name),
        "units": units, "directionality": direction(name), "statistical_type": stype,
        "expected_valid_range_where_supported": valid, "known_missingness_behavior": missing,
        "known_sentinel_behavior": sentinel, "zero_denominator_behavior": denominator,
        "approved_baseline_cleaning_rule": cleaning, "earliest_plausible_observation_time": earliest,
        "completed_flow_export_availability": availability,
        "historical_exporter_verification_status": history,
        "deployment_availability_status": deployment,
        "potential_scenario_capture_shortcut_risk": risk,
        "potential_algebraic_redundancy_hypothesis": redundancy,
        "candidate_transformation_eligibility": candidate,
        "proposed_MI_estimator_treatment": mi, "evidence_source": "; ".join(evidence),
        "confidence_level": confidence, "unresolved_questions": unresolved,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    config = json.loads((ROOT / "configs/data/protocol_a_binary.json").read_text(encoding="utf-8"))
    features = config["feature_allowlist"]
    if len(features) != 66 or len(set(features)) != 66:
        raise SystemExit("Protocol A allowlist must contain exactly 66 unique ordered names")
    rows = [row(name, i) for i, name in enumerate(features, 1)]
    if not args.force and args.output.exists():
        raise SystemExit(f"refusing to overwrite existing inventory: {args.output}")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, extrasaction="raise")
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {args.output} ({len(rows)} features, {len(FIELDS)} fields)")
    for key, label in CATEGORY.items():
        print(f"{label}: {sum(row['feature_category'] == label for row in rows)}")


if __name__ == "__main__":
    main()
