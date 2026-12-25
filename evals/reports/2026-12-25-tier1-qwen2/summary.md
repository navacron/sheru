# sheru vs pi

- **Candidate:** sheru `a688d90`, model `local/qwen-local`
- **Baseline:** pi `1.12.0`, model `qwen-local`
- **Jobs:** `evals/jobs/qwen2-sheru`, `evals/jobs/qwen2-pi`

## Result

Success difference over 10 tasks: **+0.0 points**, 95% interval +0.0 to +0.0. Verdict: meets the target: the whole interval is above -5 points.

Tokens per solved attempt: 0.58 times the baseline (target: at most 1.10).

| | sheru | pi |
|---|---|---|
| Attempts | 30 | 30 |
| Success | 100.0% | 100.0% |
| Tokens per solved attempt | 6,346 | 10,988 |
| Uncached input tokens | 25,451 | 33,907 |
| Cached input tokens | 149,088 | 275,104 |
| Output tokens | 15,842 | 20,624 |
| Cost | unknown | unknown |
| Mean agent time | 8.7 s | 10.9 s |
| Mean turns | 4.9 | n/a |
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
| sheru/implement-function | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/long-log | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/pagination-bug | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/rename-across-files | ✓ ✓ ✓ | ✓ ✓ ✓ |

## Notes

- **Replaces an earlier run** the same day, which is not kept. Pi's version changed from 1.11.0 to 1.12.0 in the middle of it, and one Pi attempt failed while installing. Its results were close to these: Sheru 30 of 30, Pi 29 of 30, and Sheru used 0.54 times Pi's tokens per solved attempt.
- **Cost is unknown** because the model runs on a local server and has no price.
- **No task here uses images**, so this tier does not cover the image gap found in tier 2a.
