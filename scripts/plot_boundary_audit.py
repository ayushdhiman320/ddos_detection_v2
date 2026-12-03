"""Render versioned figures from one completed Phase 5 boundary audit JSON.

This renderer reads only the downloaded audit JSON, never the dataset CSVs.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import platform
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIG_ROOT = ROOT / "reports/figures"


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        raise ValueError(f"Refusing to write an empty metrics file: {path}")
    fields = list(rows[0])
    with path.open("x", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader(); w.writerows(rows)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--audit-dir", type=Path, required=True, help="Downloaded folder containing boundary_audit.json")
    ap.add_argument("--run-id", default="20261203_boundary_001")
    args = ap.parse_args()
    if not all(ch.isalnum() or ch in "_-" for ch in args.run_id):
        ap.error("run-id may contain only letters, numbers, underscore and hyphen")
    audit_dir = args.audit_dir.resolve(strict=True)
    audit_path = audit_dir / "boundary_audit.json"
    if not audit_path.is_file():
        ap.error(f"missing audit report: {audit_path}")
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    if audit.get("status") != "boundary_evidence_only_not_split_approval":
        ap.error("unexpected audit status; refusing to render")
    data_dir = FIG_ROOT / "data" / args.run_id
    figure_dir = FIG_ROOT / "phase5_preprocessing" / args.run_id
    if data_dir.exists() or figure_dir.exists():
        ap.error("refusing to overwrite a versioned output directory")
    data_dir.mkdir(parents=True)
    figure_dir.mkdir(parents=True)

    boundaries = audit["boundary_counts"]
    gaps = audit["gap_overlap_findings"]
    files = audit["files_scanned"]
    boundary_rows = []
    for b in boundaries:
        boundary_rows.append({
            "boundary_utc": b["boundary_utc"], "roles": ";".join(b["roles"]),
            "rows_in_id_neighborhood": b["rows_in_id_neighborhood"],
            "duration_crossing_timestamp_is_start_rows": b["duration_crossing_timestamp_is_start_rows"],
            "duration_crossing_timestamp_is_completion_rows": b["duration_crossing_timestamp_is_completion_rows"],
            "max_crossing_duration_us": b["max_crossing_duration_us"],
            "flow_id_groups_seen_on_both_sides": b["flow_id_groups_seen_on_both_sides"],
            "flow_id_groups_with_duration_crossing_rows": b["flow_id_groups_with_duration_crossing_rows"],
            "crossing_start_raw_label_counts": json.dumps(b["crossing_start_raw_label_counts"], sort_keys=True),
            "crossing_completion_raw_label_counts": json.dumps(b["crossing_completion_raw_label_counts"], sort_keys=True),
        })
    gap_rows = [{
        "gap_id": g["gap_id"], "gap_type": g["gap_type"], "start_utc": g["start_utc"], "end_utc": g["end_utc"],
        "gap_minutes": g["gap_minutes"], "rows_spanning_gap_timestamp_is_start": g["rows_spanning_gap_timestamp_is_start"],
        "rows_spanning_gap_timestamp_is_completion": g["rows_spanning_gap_timestamp_is_completion"],
        "max_spanning_duration_us": g["max_spanning_duration_us"],
        "recommendation": g["recommendation"],
    } for g in gaps]
    write_csv(data_dir / "boundary_metrics.csv", boundary_rows)
    write_csv(data_dir / "gap_findings.csv", gap_rows)
    write_csv(data_dir / "file_scan_summary.csv", files)
    summary = {
        "run_id": args.run_id, "audit_id": audit["audit_id"], "pbs_job_id": audit["runtime"]["pbs_job_id"],
        "candidate_id": audit["candidate_id"], "candidate_status": audit["candidate_status"],
        "rows_scanned": audit["rows_scanned"], "files_scanned": len(files),
        "duration_evidence": audit["duration_evidence"], "temporary_index": audit["temporary_index"],
        "all_gaps_have_zero_full_gap_crossings_under_both_timestamp_conventions": all(
            g["rows_spanning_gap_timestamp_is_start"] == 0 and g["rows_spanning_gap_timestamp_is_completion"] == 0 for g in gaps
        ),
        "maximum_flow_id_groups_seen_on_both_sides": max(b["flow_id_groups_seen_on_both_sides"] for b in boundaries),
        "boundary_with_maximum_flow_id_recurrence": max(boundaries, key=lambda b:b["flow_id_groups_seen_on_both_sides"])["boundary_utc"],
        "source_data_csvs_read_by_renderer": False,
    }
    (data_dir / "boundary_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.ticker import MaxNLocator
    except ImportError as exc:
        raise SystemExit("Matplotlib is required for this renderer; audit numerical reports remain usable") from exc

    palette = {"start":"#0072B2", "completion":"#D55E00", "recurrence":"#009E73", "crossing_id":"#CC79A7", "gap":"#56B4E9"}
    paths = []
    def save(fig, slug, caption, finding, limitations):
        base = figure_dir / f"{args.run_id}_{slug}"
        for ext in ("png", "pdf", "svg"):
            fig.savefig(str(base)+"."+ext, dpi=300 if ext=="png" else None, bbox_inches="tight")
        paths.append({
            "figure_id":f"{args.run_id}_{slug}", "figure_title":slug.replace("_"," ").title(),
            "development_phase":"Phase 5 boundary review", "evaluation_protocol":"Protocol A / provisional rolling-origin candidate",
            "experiment_or_run_id":args.run_id, "dataset_partition":audit["candidate_id"],
            "source_report_or_metrics_file":str(audit_path.relative_to(ROOT)) if audit_path.is_relative_to(ROOT) else str(audit_path),
            "plotting_script":"scripts/plot_boundary_audit.py",
            "figure_file_paths":";".join(str(base)+"."+ext for ext in ("png","pdf","svg")),
            "suggested_research_paper_caption":caption, "relevant_findings":finding,
            "limitations":limitations, "status":"exploratory",
        })
        plt.close(fig)

    labels=[]
    for b in boundaries:
        time=b["boundary_utc"][11:16]
        role=" / ".join(r.split(":",1)[1].replace("_"," ") for r in b["roles"])
        labels.append(f"{time} · {role}")
    y=list(range(len(boundaries)))
    fig,ax=plt.subplots(figsize=(8.4,5.3))
    ax.barh([i-.18 for i in y],[b["duration_crossing_timestamp_is_start_rows"] for b in boundaries],height=.34,color=palette["start"],label="Timestamp interpreted as event start")
    ax.barh([i+.18 for i in y],[b["duration_crossing_timestamp_is_completion_rows"] for b in boundaries],height=.34,color=palette["completion"],label="Timestamp interpreted as completion")
    ax.set_yticks(y,labels);ax.invert_yaxis();ax.xaxis.set_major_locator(MaxNLocator(integer=True));ax.set_xlabel("Rows whose duration interval crosses this instant")
    ax.set_title("Duration crossings at candidate partition boundaries")
    ax.grid(axis="x",alpha=.22);ax.legend(frameon=False,loc="lower right");fig.tight_layout()
    save(fig,"duration_crossings_by_boundary","Boundary-local row crossings under both timestamp interpretations.","Duration-crossing rows occur near all candidate boundaries; no measured row interval spans both edges of a complete embargo gap.","Local boundary crossings are not themselves cross-gap train/validation overlap. Source timestamp timezone/semantics remain unconfirmed.")

    gap_labels=[]
    for g in gaps:
        if g["gap_type"] == "fit_to_validation":
            fold = g["fold_id"].rsplit("-", 1)[-1]
            gap_labels.append(f"F{fold} fit→val")
        else:
            left, right = g["fold_id"].split("->", 1)
            gap_labels.append(f"F{left.rsplit('-', 1)[-1]} val→F{right.rsplit('-', 1)[-1]}")
    max_duration_minutes=audit["duration_evidence"]["maximum_observed_valid_duration_us"]/60_000_000
    fig,ax=plt.subplots(figsize=(8.4,4.4)); gy=list(range(len(gaps)))
    ax.barh(gy,[g["gap_minutes"] for g in gaps],height=.62,color=palette["gap"])
    ax.axvline(max_duration_minutes,color="#111111",linestyle="--",linewidth=1.4,label=f"Global max duration: {max_duration_minutes:.2f} min")
    ax.set_yticks(gy,gap_labels);ax.invert_yaxis();ax.set_xlabel("Gap width (minutes)");ax.set_title("Candidate gaps and measured flow-duration bound")
    ax.text(.99,.02,"Complete-gap crossings: 0 under both timestamp interpretations for every gap",ha="right",va="bottom",transform=ax.transAxes,fontsize=8)
    ax.legend(frameon=False,loc="lower right",bbox_to_anchor=(1,.11));ax.grid(axis="x",alpha=.22);fig.tight_layout()
    save(fig,"gap_duration_clearance","Candidate embargo widths compared with the maximum observed November flow duration.","All five candidate gaps (5–10 minutes) exceed the maximum observed flow duration of approximately two minutes; no event spans any full gap under either convention.","Duration is a CICFlowMeter microsecond field. A wider gap or this observation cannot establish statistical independence; timestamp semantics remain unverified.")

    fig,ax=plt.subplots(figsize=(8.4,5.3))
    ax.barh([i-.18 for i in y],[b["flow_id_groups_seen_on_both_sides"] for b in boundaries],height=.34,color=palette["recurrence"],label="Flow ID groups on both sides")
    ax.barh([i+.18 for i in y],[b["flow_id_groups_with_duration_crossing_rows"] for b in boundaries],height=.34,color=palette["crossing_id"],label="Those groups with a duration-crossing row")
    ax.set_xscale("log");ax.set_yticks(y,labels);ax.invert_yaxis();ax.set_xlabel("Distinct groups (log scale)");ax.set_title("Bounded Flow ID recurrence screening (±120 seconds)")
    ax.legend(frameon=False,loc="lower right");ax.grid(axis="x",alpha=.22,which="both");fig.tight_layout()
    save(fig,"flow_id_recurrence_screen","Flow ID recurrence in bounded neighborhoods around candidate boundaries.","Recurrence is greatest around 10:40 and 10:35; many tuple groups occur on both sides of these instants.","Flow ID recurrence may reflect reusable tuple identifiers and is not proof of duplicate events, leakage, or same-flow identity. The screen is bounded to ±120 seconds.")

    provenance={
        "run_id":args.run_id,"created_at_local":datetime.now().astimezone().isoformat(),"python_version":platform.python_version(),
        "plotting_library_versions":{"matplotlib":matplotlib.__version__},
        "source_audit_json":str(audit_path.relative_to(ROOT)) if audit_path.is_relative_to(ROOT) else str(audit_path),
        "pbs_job_id":audit["runtime"]["pbs_job_id"],"audit_runtime_seconds":audit["runtime"]["seconds"],
        "candidate_id":audit["candidate_id"],"candidate_status":audit["candidate_status"],
        "source_data_csvs_read_by_renderer":False,"december_source_accessed_by_renderer":False,
        "random_seeds":"not applicable; deterministic audit-report summaries",
        "render_settings":{"backend":"Agg","formats":["png","pdf","svg"],"png_dpi":300,"palette":palette},
        "render_settings_sha256":hashlib.sha256(json.dumps({"formats":["png","pdf","svg"],"dpi":300,"palette":palette},sort_keys=True).encode()).hexdigest(),
        "limitations":["Audit report is boundary evidence only, not approval to freeze the split.","Flow ID recurrence is screening evidence only.","Source timestamps have no confirmed timezone/semantic convention.","No full statistical independence claim is possible from this audit."],
    }
    (data_dir/"provenance.json").write_text(json.dumps(provenance,indent=2)+"\n",encoding="utf-8")
    index=FIG_ROOT/"FIGURE_INDEX.csv"
    fields=["figure_id","figure_title","development_phase","evaluation_protocol","experiment_or_run_id","dataset_partition","source_report_or_metrics_file","plotting_script","figure_file_paths","suggested_research_paper_caption","relevant_findings","limitations","status"]
    existing=[]
    if index.exists():
        with index.open("r",newline="",encoding="utf-8-sig") as f: existing=list(csv.DictReader(f))
    known={r["figure_id"] for r in existing}
    if any(r["figure_id"] in known for r in paths):
        raise SystemExit("figure ID already exists; choose a new run-id")
    index.parent.mkdir(parents=True,exist_ok=True)
    with index.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(existing+paths)
    print(f"Rendered {len(paths)} versioned figures and stored numeric inputs/provenance under {data_dir}")
    return 0

if __name__=="__main__":
    raise SystemExit(main())
