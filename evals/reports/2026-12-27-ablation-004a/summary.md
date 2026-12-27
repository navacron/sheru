# sheru vs sheru

- **Candidate:** sheru `d67958c-dirty`, model `local/qwen-local`
- **Baseline:** sheru `d67958c-dirty`, model `local/qwen-local`
- **Jobs:** `evals/jobs/ablation-004a-on`, `evals/jobs/ablation-004a-off`

## Result

Success difference over 16 tasks: **+0.0 points**, 95% interval +0.0 to +0.0. Verdict: meets the target: the whole interval is above -5 points.

Tokens per solved attempt: 1.79 times the baseline (target: at most 1.10).

| | sheru | sheru |
|---|---|---|
| Attempts | 48 | 48 |
| Success | 100.0% | 100.0% |
| Tokens per solved attempt | 54,558 | 30,550 |
| Uncached input tokens | 313,203 | 181,023 |
| Cached input tokens | 2,206,752 | 1,222,880 |
| Output tokens | 98,822 | 62,514 |
| Cost | unknown | unknown |
| Mean agent time | 45.6 s | 32.6 s |
| Mean turns | 7.6 | 6.7 |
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
