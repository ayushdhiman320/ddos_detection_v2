# Figure captions and inputs

## Figure 1: Source-stream throughput

Unique source records processed per second during streaming; adapter fold views overlap and are not summed.

## Figure 2: Runtime component comparison

Source-stream and statistical-finalization wall times from unambiguous fields; CSV/JSON setup and total time are reported separately.

## Figure 3: Worker peak RSS

Peak worker-process RSS (`resource.ru_maxrss`) for each synthetic workload. PBS scheduler `resources_used.mem` is a separate accounting measure.

## Figure 4: Streaming scalability

Only the two observed synthetic sizes are plotted; no intermediate measurements or real-data extrapolation is implied.

## Figure 5: Fold support conservation

For each fold view, assigned rows equal eligible plus excluded rows. Adapter Fold 1/Fold 2 populations overlap; they are not unique source counts.

## Figure 6: Sample capacity utilization

Largest raw-label states and descriptive samples are shown per fold. Seed counts were reconciled for both approved seeds; no real-fold sample is represented.

Source data: `reports/figures/data/20261209_phase6_3_synthetic_benchmark_51193_001/benchmark_workloads.csv`, `fold_support.csv`, and `sampling_capacity.csv`. All measurements are synthetic-only.
