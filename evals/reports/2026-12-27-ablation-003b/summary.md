# sheru vs sheru

- **Candidate:** sheru `d67958c`, model `local/qwen-local`
- **Baseline:** sheru `d67958c`, model `local/qwen-local`
- **Jobs:** `evals/jobs/ablation-003b-on`, `evals/jobs/ablation-003b-off`

## Result

Success difference over 1 tasks: **+0.0 points**, 95% interval +0.0 to +0.0. Verdict: meets the target: the whole interval is above -5 points.

Tokens per solved attempt: 1.12 times the baseline (target: at most 1.10).

| | sheru | sheru |
|---|---|---|
| Attempts | 5 | 5 |
| Success | 100.0% | 100.0% |
| Tokens per solved attempt | 148,676 | 132,998 |
| Uncached input tokens | 89,037 | 82,479 |
| Cached input tokens | 625,280 | 559,136 |
| Output tokens | 29,064 | 23,373 |
| Cost | unknown | unknown |
| Mean agent time | 85.4 s | 73.0 s |
| Mean turns | 13.2 | 13.2 |
| Exceptions | 0 | 0 |

## Per task

| Task | sheru | sheru |
|---|---|---|
| sheru/helper-bugs | ✓ ✓ ✓ ✓ ✓ | ✓ ✓ ✓ ✓ ✓ |
