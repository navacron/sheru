# sheru vs pi

- **Candidate:** sheru `c63003c`, model `local/qwen-local`
- **Baseline:** pi `1.12.0`, model `qwen-local`
- **Jobs:** `evals/jobs/fix-sheru`, `evals/jobs/fix-pi`

## Result

Success difference over 16 tasks: **+0.0 points**, 95% interval +0.0 to +0.0. Verdict: meets the target: the whole interval is above -5 points.

Tokens per solved attempt: 0.73 times the baseline (target: at most 1.10).

| | sheru | pi |
|---|---|---|
| Attempts | 16 | 16 |
| Success | 100.0% | 100.0% |
| Tokens per solved attempt | 27,464 | 37,835 |
| Uncached input tokens | 55,212 | 126,985 |
| Cached input tokens | 365,696 | 448,736 |
| Output tokens | 18,517 | 29,638 |
| Cost | unknown | unknown |
| Mean agent time | 30.4 s | 40.5 s |
| Mean turns | 6.3 | n/a |
| Exceptions | 0 | 0 |

## Per task

| Task | sheru | pi |
|---|---|---|
| sheru/add-cli-option | ✓ | ✓ |
| sheru/big-file-bug | ✓ | ✓ |
| sheru/config-merge | ✓ | ✓ |
| sheru/csv-report | ✓ | ✓ |
| sheru/extract-validation | ✓ | ✓ |
| sheru/failing-test | ✓ | ✓ |
| sheru/field-reports | ✓ | ✓ |
| sheru/helper-bugs | ✓ | ✓ |
| sheru/implement-function | ✓ | ✓ |
| sheru/incident-triage | ✓ | ✓ |
| sheru/long-log | ✓ | ✓ |
| sheru/many-failures | ✓ | ✓ |
| sheru/pagination-bug | ✓ | ✓ |
| sheru/rename-across-files | ✓ | ✓ |
| sheru/screenshot-error | ✓ | ✓ |
| sheru/slow-report | ✓ | ✓ |
