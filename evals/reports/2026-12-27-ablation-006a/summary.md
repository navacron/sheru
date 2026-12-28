# sheru vs sheru

- **Candidate:** sheru `a093fb1`, model `local/qwen-local`
- **Baseline:** sheru `a093fb1`, model `local/qwen-local`
- **Jobs:** `evals/jobs/ablation-006a-on`, `evals/jobs/ablation-006a-off`

## Result

Success difference over 16 tasks: **+0.0 points**, 95% interval +0.0 to +0.0. Verdict: meets the target: the whole interval is above -5 points.

Tokens per solved attempt: 1.47 times the baseline (target: at most 1.10).

| | sheru | sheru |
|---|---|---|
| Attempts | 48 | 48 |
| Success | 100.0% | 100.0% |
| Tokens per solved attempt | 53,073 | 36,116 |
| Uncached input tokens | 317,840 | 199,703 |
| Cached input tokens | 2,158,144 | 1,476,608 |
| Output tokens | 71,517 | 57,268 |
| Cost | unknown | unknown |
| Mean agent time | 39.0 s | 31.9 s |
| Mean turns | 7.6 | 7.0 |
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
