# Evaluation

This document records measured results only. Nothing here is an estimate.

## Anomaly detection: statistical baseline vs Isolation Forest

### Methods

- **IQR rule (baseline).** Each numeric column is judged on its own. A value is flagged if it lies more than
  1.5 x IQR below the first quartile or above the third quartile. Columns with fewer than 8 values, or with an IQR of 0,
  are skipped.
- **Isolation Forest.** All usable numeric columns are scored together (200 trees, fixed random seed, missing values
  replaced by the column median). The top 5% of rows by anomaly score are reported.

Both methods report "statistically unusual" values. They cannot tell a data-entry error from a legitimate extreme value,
and they never claim fraud.

### Test data

`sample_data/website_llm_test_dataset.csv` (68 rows; synthetic). It mixes orders, products and FAQ rows, and contains
deliberately planted problems. Numeric problems used as the checklist (rule: rating must be 1 to 5, stock must not be
negative):

| Row | Column | Value |
|---|---|---|
| 5 | stock_units | -8 |
| 7 | rating | 7.8 |
| 46 | rating | 11.0 |
| 61 | stock_units | -2 |

This checklist comes from reading the file, not from an external source.

### Results (row level)

| | IQR rule | Isolation Forest |
|---|---|---|
| Rows flagged | 12 (14 flagged values) | 3 |
| Problem rows found | 3 of 4 (rows 5, 7, 46) | 2 of 4 (rows 7, 46) |
| Precision | 25% | 67% |
| Recall | 75% | 50% |
| Missed | row 61 (value sits exactly on the lower limit) | rows 5 and 61 |

Reproduce:

```
uv run python scripts\anomalies.py ..\sample_data\website_llm_test_dataset.csv iqr
uv run python scripts\anomalies.py ..\sample_data\website_llm_test_dataset.csv isolation_forest
```

### Observations

- The IQR rule produced many false alarms because the table mixes record types: normal product stock levels fall
  outside the range set by the small stock numbers on order rows. A genuinely expensive product (price 59,999) was
  flagged four times.
- Isolation Forest flagged far fewer rows and found both impossible ratings, but did not rank the negative stock
  values in its top 3.
- A simple rule check (rating between 1 and 5, stock at least 0) would find all four problems with no false alarms,
  but needs domain knowledge that neither statistical method has.

### Limitations

- One small file with four known problems. These figures describe behaviour on this file and say nothing about
  accuracy in general.
- Missing values are replaced by the median for Isolation Forest, which can hide rows with many missing values.
- Text problems (the word "freee" in a price column, misspelled categories) are invisible to both methods. The profile
  endpoint reports them as data-quality issues instead.
- Isolation Forest always returns the top 5% of rows, even when nothing is wrong.


## Natural-language questions: run 1 (baseline)

### Setup

54 questions on the synthetic CSV (38 answerable with a gold plan, 16 that should be refused: out of scope, missing
column, ambiguous). Expected rows come from running each gold plan through our own engine and were cross-checked
with pandas. Model: gemini-3.1-flash-lite on the free tier. Prompt v1: the column schema plus the known values of
text columns with 12 or fewer distinct values. One full run; model output varies from run to run. Raw results are in
`backend/evaluation/results/` (the file name carries the run time).

### Results

| Measure | Result |
|---|---|
| Answerable questions answered correctly | 34 of 38 (89.5%) |
| Wrong answers | 4 |
| Should-refuse questions handled safely | 15 of 16 (93.8%) |
| Answered a question that should have been refused | 1 |
| Plans stopped by the validation guard | 0 |
| Provider errors / cases needing a retry | 0 / 1 |
| Latency (final attempt only) | median 1.7 s, p95 6.6 s |

### Failures

| Case | Question | Cause |
|---|---|---|
| N12 | Total stock for each product category | Dropped the record-type filter |
| N14 | Average rating of Audio products | Filtered on `title` instead of `category`; `category` has 17 distinct values, above the hint limit of 12 |
| N15 | How many Audio products | Counted all Audio rows (21) instead of products (4); no record-type filter |
| R04 | Three products with the highest MRP | Returned one number with no names; plan lacked `group_by title` |
| M05 | What is the total revenue | Summed `mrp_inr` (a list price) and labelled it revenue |

### Limits of this run

- The validation guard was never triggered, so this run says nothing about its rejection rate. Unit tests cover it.
- The benchmark is small and was written by the developer. One wrong answer moves a percentage by about 2.6 points.
- The same questions will be used to measure any prompt change. Improvements on them can reflect tuning, so a second,
  untouched question set is needed to check that a change generalises.
- M05 shows a risk that validation cannot remove: a valid column used for the wrong concept. The plan is shown with
  every answer so a person can notice it.
