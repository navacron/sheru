# sheru vs sheru

- **Candidate:** sheru `1ef92ce-dirty`, model `local/qwen-local`
- **Baseline:** sheru `1ef92ce`, model `local/qwen-local`
- **Jobs:** `evals/jobs/m4-resume`, `evals/jobs/m4-sheru`

## Result

Success difference over 15 tasks: **+0.0 points**, 95% interval +0.0 to +0.0. Verdict: meets the target: the whole interval is above -5 points.

Tokens per solved attempt: 1.59 times the baseline (target: at most 1.10).

| | sheru | sheru |
|---|---|---|
| Attempts | 45 | 45 |
| Success | 100.0% | 100.0% |
| Tokens per solved attempt | 22,184 | 13,916 |
| Uncached input tokens | 123,483 | 105,698 |
| Cached input tokens | 827,424 | 479,904 |
| Output tokens | 47,352 | 40,621 |
| Cost | unknown | unknown |
| Mean agent time | 31.7 s | 27.0 s |
| Mean turns | 3.8 | 5.5 |
| Exceptions | 0 | 0 |

## Per task

| Task | sheru | sheru |
|---|---|---|
| sheru/add-cli-option | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/big-file-bug | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/config-merge | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/csv-report | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/extract-validation | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/failing-test | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/field-reports | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/implement-function | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/incident-triage | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/long-log | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/many-failures | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/pagination-bug | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/rename-across-files | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/screenshot-error | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/slow-report | ✓ ✓ ✓ | ✓ ✓ ✓ |
