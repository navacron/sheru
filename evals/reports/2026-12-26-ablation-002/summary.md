# sheru vs sheru

- **Candidate:** sheru `cb4ac1d`, model `local/qwen-local`
- **Baseline:** sheru `cb4ac1d`, model `local/qwen-local`
- **Jobs:** `evals/jobs/ablation-002-on`, `evals/jobs/ablation-002-off`

## Result

Success difference over 14 tasks: **+0.0 points**, 95% interval +0.0 to +0.0. Verdict: meets the target: the whole interval is above -5 points.

Tokens per solved attempt: 1.26 times the baseline (target: at most 1.10).

| | sheru | sheru |
|---|---|---|
| Attempts | 42 | 42 |
| Success | 100.0% | 100.0% |
| Tokens per solved attempt | 11,285 | 8,930 |
| Uncached input tokens | 92,413 | 70,380 |
| Cached input tokens | 348,000 | 273,664 |
| Output tokens | 33,551 | 30,998 |
| Cost | unknown | unknown |
| Mean agent time | 31.5 s | 26.4 s |
| Mean turns | 5.3 | 5.2 |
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
| sheru/implement-function | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/incident-triage | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/long-log | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/many-failures | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/pagination-bug | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/rename-across-files | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/screenshot-error | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/slow-report | ✓ ✓ ✓ | ✓ ✓ ✓ |
