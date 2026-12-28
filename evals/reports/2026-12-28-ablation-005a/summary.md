# sheru vs sheru

- **Candidate:** sheru `e37f8f8`, model `local/qwen-local`
- **Baseline:** sheru `e37f8f8`, model `local/qwen-local`
- **Jobs:** `evals/jobs/ablation-005a-on`, `evals/jobs/ablation-005a-off`

## Result

Success difference over 16 tasks: **+0.0 points**, 95% interval +0.0 to +0.0. Verdict: meets the target: the whole interval is above -5 points.

Tokens per solved attempt: 0.81 times the baseline (target: at most 1.10).

| | sheru | sheru |
|---|---|---|
| Attempts | 48 | 48 |
| Success | 100.0% | 100.0% |
| Tokens per solved attempt | 24,236 | 29,976 |
| Uncached input tokens | 188,669 | 174,611 |
| Cached input tokens | 911,744 | 1,207,456 |
| Output tokens | 62,926 | 56,788 |
| Cost | unknown | unknown |
| Mean agent time | 33.2 s | 31.5 s |
| Mean turns | 6.0 | 6.3 |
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
| sheru/helper-bugs | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/implement-function | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/incident-triage | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/long-log | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/many-failures | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/pagination-bug | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/rename-across-files | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/screenshot-error | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/slow-report | ✓ ✓ ✓ | ✓ ✓ ✓ |
