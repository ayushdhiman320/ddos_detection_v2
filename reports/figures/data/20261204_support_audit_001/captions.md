# Figure captions and limitations

## Assigned and Retained Row Support

Rows assigned to the approved fit, validation, and outer diagnostic partitions before containment and retained/contained afterward. The lower panel shows unique exclusions and their percentage of each assigned partition.

**Findings:** Fit and validation losses are small in total; outer support is shown as a separate diagnostic population.

**Limitations:** Counts are aggregate report-derived values. Outer-tail containment is diagnostic only and is not model-selection support.

## Binary Class Support and Imbalance

BENIGN and ATTACK support by fold/partition before and after conservative containment, with the ATTACK-to-BENIGN ratio shown below.

**Findings:** Both classes remain represented in all fit, validation, and outer diagnostic partitions; class ratio shifts are modest relative to the initial imbalance.

**Limitations:** Validation and fit distributions are highly imbalanced. Fold 1 is a stress evaluation; Folds 2 and 3 are primary model-selection folds. Outer diagnostic support is not used for model selection.

## Unique Boundary Exclusions

Unique row exclusions allocated once to a primary partition boundary; labels at right show each count and its share of that assigned partition.

**Findings:** Primary exclusions occur at fit/validation starts or ends; no row is double-counted across scenario failures.

**Limitations:** The audit uses two candidate timestamp interpretations. Scenario-specific failure columns are nonexclusive and are not summed here.

## Validation Attack-Label Coverage

Post-containment attack-label support in each fold's validation partition. Labels marked with an asterisk have validation support but no retained support in that fold's fit interval.

**Findings:** Across all three validations, seven raw attack labels are represented; the primary model-selection folds (2 and 3) jointly cover MSSQL, UDP, Syn and UDPLag.

**Limitations:** Fold 1 is reported as a separate low-data/unseen-attack stress evaluation and is not included in the primary model-selection aggregate. Raw labels are not remapped here.

## Lower-Support Binary Class Retention

Retention of the less-supported binary class in each fold partition; the class is selected from before-containment counts, so it can differ by partition. Outer validation is diagnostic only.

**Findings:** Both binary classes remain represented. Fold 1 fit has ATTACK as its lower-support class; BENIGN is the lower-support class in the other fit/validation partitions. Fold 3 validation retains 4,922/5,008 BENIGN rows (98.283%), a 1.717% reduction.

**Limitations:** The chart identifies the lower-support class descriptively and does not represent model-level performance or global unique rows. Fold partitions may overlap across rolling-origin folds.
