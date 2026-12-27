# sheru vs pi

- **Candidate:** sheru `1ef92ce`, model `local/qwen-local`
- **Baseline:** pi `1.12.0`, model `qwen-local`
- **Jobs:** `evals/jobs/m4-sheru`, `evals/jobs/m4-pi`

## Result

Success difference over 15 tasks: **+4.4 points**, 95% interval +0.0 to +13.3. Verdict: meets the target: the whole interval is above -5 points.

Tokens per solved attempt: 0.40 times the baseline (target: at most 1.10).

| | sheru | pi |
|---|---|---|
| Attempts | 45 | 45 |
| Success | 100.0% | 95.6% |
| Tokens per solved attempt | 13,916 | 34,950 |
| Uncached input tokens | 105,698 | 483,525 |
| Cached input tokens | 479,904 | 927,936 |
| Output tokens | 40,621 | 91,398 |
| Cost | unknown | unknown |
| Mean agent time | 27.0 s | 49.6 s |
| Mean turns | 5.5 | n/a |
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
| sheru/field-reports | ✓ ✓ ✓ | ✗ ✓ ✗ |
| sheru/implement-function | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/incident-triage | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/long-log | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/many-failures | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/pagination-bug | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/rename-across-files | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/screenshot-error | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/slow-report | ✓ ✓ ✓ | ✓ ✓ ✓ |
