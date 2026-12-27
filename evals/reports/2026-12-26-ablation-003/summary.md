# sheru vs sheru

- **Candidate:** sheru `1ef92ce-dirty`, model `local/qwen-local`
- **Baseline:** sheru `1ef92ce-dirty`, model `local/qwen-local`
- **Jobs:** `evals/jobs/ablation-003-on`, `evals/jobs/ablation-003-off`

## Result

Success difference over 15 tasks: **+0.0 points**, 95% interval +0.0 to +0.0. Verdict: meets the target: the whole interval is above -5 points.

Tokens per solved attempt: 0.82 times the baseline (target: at most 1.10).

| | sheru | sheru |
|---|---|---|
| Attempts | 45 | 45 |
| Success | 100.0% | 100.0% |
| Tokens per solved attempt | 18,484 | 22,598 |
| Uncached input tokens | 119,215 | 128,504 |
| Cached input tokens | 668,544 | 844,096 |
| Output tokens | 44,039 | 44,296 |
| Cost | unknown | unknown |
| Mean agent time | 28.3 s | 28.9 s |
| Mean turns | 5.7 | 6.1 |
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
