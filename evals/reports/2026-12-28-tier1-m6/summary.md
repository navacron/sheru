# sheru vs pi

- **Candidate:** sheru `8665b8d`, model `local/qwen-local`
- **Baseline:** pi `1.12.0`, model `qwen-local`
- **Jobs:** `evals/jobs/m6-sheru`, `evals/jobs/m6-pi`

## Result

Success difference over 16 tasks: **+2.1 points**, 95% interval +0.0 to +6.2. Verdict: meets the target: the whole interval is above -5 points.

Tokens per solved attempt: 1.91 times the baseline (target: at most 1.10).

| | sheru | pi |
|---|---|---|
| Attempts | 48 | 48 |
| Success | 100.0% | 97.9% |
| Tokens per solved attempt | 70,136 | 36,758 |
| Uncached input tokens | 246,752 | 427,970 |
| Cached input tokens | 3,050,336 | 1,205,664 |
| Output tokens | 69,459 | 94,000 |
| Cost | unknown | unknown |
| Mean agent time | 36.7 s | 45.8 s |
| Mean turns | 8.0 | n/a |
| Exceptions | 0 | 0 |

## Per task

| Task | sheru | pi |
|---|---|---|
| sheru/add-cli-option | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/big-file-bug | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/config-merge | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/csv-report | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/extract-validation | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/failing-test | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/field-reports | ✓ ✓ ✓ | ✓ ✓ ✗ |
| sheru/helper-bugs | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/implement-function | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/incident-triage | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/long-log | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/many-failures | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/pagination-bug | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/rename-across-files | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/screenshot-error | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/slow-report | ✓ ✓ ✓ | ✓ ✓ ✓ |
