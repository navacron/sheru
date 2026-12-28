# sheru vs sheru

- **Candidate:** sheru `a093fb1-dirty`, model `local/qwen-local`
- **Baseline:** sheru `a093fb1-dirty`, model `local/qwen-local`
- **Jobs:** `evals/jobs/ablation-006b-on`, `evals/jobs/ablation-006b-off`

## Result

Success difference over 8 tasks: **+8.3 points**, 95% interval -8.3 to +29.2. Verdict: inconclusive: the interval crosses -5 points.

Tokens per solved attempt: 2.39 times the baseline (target: at most 1.10).

| | sheru | sheru |
|---|---|---|
| Attempts | 24 | 24 |
| Success | 54.2% | 45.8% |
| Tokens per solved attempt | 925,194 | 386,863 |
| Uncached input tokens | 643,359 | 170,823 |
| Cached input tokens | 11,217,696 | 3,978,112 |
| Output tokens | 166,463 | 106,556 |
| Cost | unknown | unknown |
| Mean agent time | 226.1 s | 213.8 s |
| Mean turns | 34.6 | 24.4 |
| Exceptions | 1 | 3 |

## Excluded

Failures of the setup itself, for both harnesses (fairness rule 6):

- qemu-startup: Harbor's apt-get install got 404s from deb.debian.org before Sheru started, in every attempt of both settings (as in 2a)
- qemu-alpine-ssh: the same apt-get failure

## Per task

| Task | sheru | sheru |
|---|---|---|
| build-cython-ext | ✗ ✗ ✗ | ✗ ✗ ✗ |
| chess-best-move | ✓ ✓ ✗ | ✗ ✗ ✗ |
| configure-git-webserver | ✓ ✗ ✓ | ✓ ✗ ✗ |
| fix-code-vulnerability | ✓ ✓ ✓ | ✓ ✓ ✓ |
| log-summary-date-ranges | ✓ ✓ ✓ | ✓ ✓ ✓ |
| polyglot-c-py | ✗ ✗ ✗ | ✗ ✗ ✗ |
| regex-log | ✗ ✗ ✗ | ✓ ✗ ✗ |
| sqlite-with-gcov | ✓ ✓ ✓ | ✓ ✓ ✓ |

## Exceptions

Counted as failures. Read each transcript before rerunning anything.

- sheru: chess-best-move: AgentTimeoutError
- sheru: chess-best-move: AgentTimeoutError
- sheru: chess-best-move: AgentTimeoutError
- sheru: chess-best-move: AgentTimeoutError
