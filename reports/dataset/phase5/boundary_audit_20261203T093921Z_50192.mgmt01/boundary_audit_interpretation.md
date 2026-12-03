# Phase 5 boundary audit — interpretation

**Audit:** `boundary_20261203T093923Z`  
**PBS job:** `50192.mgmt01` — completed successfully, exit status 0  
**Candidate:** `coverage_priority_3fold` — `provisional_not_frozen`  
**Conclusion:** successful evidence collection; this report does **not** approve or freeze the split.

## Scope and execution

The job scanned the seven November capture files in `CSV-03-11/03-11/`, reading only `Flow ID`, `Timestamp`, `Flow Duration`, and `Label`, in one chunked pass. It examined 20,364,525 rows in 78.196 seconds on `gpu01` using Python 3.11.11, pandas 1.5.3, and SQLite 3.45.3. The PBS log records start 2026-12-03 15:09:21 +05:30 and finish 15:10:42 +05:30. The temporary SQLite index used 1,492,271,104 bytes; 7,331,586,048 bytes were free before scanning, and the index was deleted after summary generation.

The audit metadata confirms one source pass, the expected seven November files only, no December source access, no source modification, four selected columns, and rejection of output paths inside the dataset. These claims are supported by the downloaded JSON and job log; no local source CSV was opened to produce the interpretation or figures.

## Row totals and input quality

| November file | Rows scanned | Timestamp parse failures | Missing/nonfinite duration rows |
|---|---:|---:|---:|
| LDAP.csv | 2,113,234 | 0 | 0 |
| MSSQL.csv | 5,775,786 | 0 | 0 |
| NetBIOS.csv | 3,455,899 | 0 | 0 |
| Portmap.csv | 191,694 | 0 | 0 |
| Syn.csv | 4,320,541 | 0 | 0 |
| UDP.csv | 3,782,206 | 0 | 0 |
| UDPLag.csv | 725,165 | 0 | 0 |
| **Total** | **20,364,525** | **0** | **0** |

The observed maximum valid `Flow Duration` was 119,997,515 microseconds (about 119.998 seconds). There were no negative durations, no nonfinite/missing durations, no timestamp parse failures, and no duration above the 120-second reference used for bounded ID-neighborhood screening. This exactly supports the chosen two-minute screening radius for this scanned set; it does not validate timestamp timezone or timestamp meaning.

## Candidate gap results

All five candidate gaps had zero rows whose measured duration interval spanned both edges, under each of the two interpretations checked: `[Timestamp, Timestamp + Duration]` and `[Timestamp - Duration, Timestamp]`.

| Gap | Width | Complete-gap crossings (start / completion interpretation) | Maximum spanning duration |
|---|---:|---:|---:|
| Fold 1 fit → validation | 5 min | 0 / 0 | none |
| Fold 2 fit → validation | 5 min | 0 / 0 | none |
| Fold 3 fit → validation | 5 min | 0 / 0 | none |
| Fold 1 validation → Fold 2 validation | 10 min | 0 / 0 | none |
| Fold 2 validation → Fold 3 validation | 5 min | 0 / 0 | none |

Each gap exceeds the maximum observed duration (approximately two minutes). This is evidence that no observed duration interval bridges a complete gap under either convention. It does **not** establish independent samples or independent captures, and does not mean there are no rows near boundaries.

## Local boundary evidence

“Crossing rows” below counts rows whose duration interval crosses the instant under that interpretation. “IDs on both sides” is distinct hashed Flow ID groups occurring on both sides inside the bounded ±120-second neighborhood. It is a screening statistic, not a count of duplicated events.

| UTC boundary | Candidate role | Rows in ±120 s neighborhood | Crosses instant: start / completion | Max crossing duration (µs) | Flow ID groups on both sides | Such groups with a crossing row |
|---|---|---:|---:|---:|---:|---:|
| 09:55 | F1 fit end | 591 | 23 / 29 | 119,657,359 | 29 | 26 |
| 10:00 | F1 validation start | 275,588 | 18 / 1 | 118,796,704 | 16 | 16 |
| 10:30 | F1 validation end | 451,059 | 9 / 54 | 118,926,815 | 83 | 42 |
| 10:35 | F2 fit end | 2,188,520 | 25 / 89 | 12,373,347 | 9,741 | 42 |
| 10:40 | F2 validation start | 2,166,434 | 69 / 30 | 68,706,757 | 64,908 | 21 |
| 11:00 | F2 validation end / F3 fit end | 1,835,310 | 633 / 674 | 114,137,566 | 264 | 16 |
| 11:05 | F3 validation start | 2,127 | 16 / 35 | 119,932,246 | 18 | 16 |
| 11:40 | F3 validation end | 1,140 | 58 / 30 | 119,513,004 | 13 | 13 |

Boundary-local duration crossings exist, including 633/674 rows at 11:00. That is not by itself a full-gap crossing: the separate complete-gap check found zero rows spanning both gap edges. The largest bounded Flow ID recurrence counts occur around 10:40 (64,908 groups) and 10:35 (9,741 groups). Repeated tuple-like identifiers can recur without representing the same event. Hash recurrence does not demonstrate duplicate traffic, leakage, or flow identity. The recurrence examples file contains 276 sampled examples and carries this limitation.

The large neighborhood row counts at 10:35 and 10:40 and recurrence spike at 10:40 merit review when defining the experiment. They do not, on their own, invalidate the candidate or prove a leakage mechanism. The small Fold 3 validation-start neighborhood (2,127 rows) also reflects the available candidate interval and should be considered alongside fold size and label coverage.

## Interpretation and limitations

1. **The job succeeded.** PBS exit status is 0; the seven scans and report writes appear in its log; JSON runtime metadata agrees with the job.
2. **The candidate passes the measured complete-gap duration check.** No interval bridges both edges of any proposed gap under either timestamp convention, and all gaps exceed the maximum observed duration.
3. **This is not a split approval.** The audit explicitly reports `boundary_evidence_only_not_split_approval` and `provisional_not_frozen`. No frozen manifest was generated.
4. **Flow ID recurrence is inconclusive.** It is bounded screening evidence based on a hashed identifier and cannot be interpreted as same-event identity or leakage.
5. **Timestamp provenance remains unresolved.** The source timezone is unconfirmed; the audit checks both possible duration-span directions but cannot establish which convention or timezone is correct.
6. **No model or preprocessing result exists.** The job did not fit an imputer/scaler, transform a dataset, select features, or train/evaluate a model. This audit is not the separate synthetic compatibility probe; HPC compatibility is not established by a successful audit alone.

## Recommended next review gates

- Review this report, the exact candidate intervals, raw-label support, and the strong bounded Flow ID recurrence near 10:35–10:40.
- Resolve the source timestamp timezone/semantics as far as available provenance permits; retain the dual-convention limitation in any protocol statement if unresolved.
- Freeze the selected metric, decision threshold/rule, and Fold 2–3 aggregation before training. The current proposed aggregate is the equal arithmetic mean of a single selected metric across Folds 2 and 3; Fold 1 remains a separate low-data stress result.
- Only after explicit owner review, publish a frozen inner-fold manifest and boundary-audit record. Then run the synthetic HPC compatibility probe before any dataset-level fit.
- Do not open December source CSVs, run a full cleaned-data transform, or train models at this stage.

## Files and figures

Raw downloaded outputs are alongside this report: `boundary_audit.json`, `boundary_counts.csv`, `file_scan_summary.csv`, `flow_id_recurrence_examples.csv`, `gap_overlap_findings.csv`, and `ddos_v2_boundary_audit.o50192`. Three exploratory figures and their numerical inputs/provenance are in `reports/figures/phase5_preprocessing/20261203_boundary_002/` and `reports/figures/data/20261203_boundary_002/`. Run `20261203_boundary_001` is superseded because one gap-axis label was malformed; the corrected labels appear in run 002.
