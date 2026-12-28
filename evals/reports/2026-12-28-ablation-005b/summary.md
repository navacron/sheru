# sheru vs sheru

- **Candidate:** sheru `e37f8f8-dirty`, model `local/qwen-local`
- **Baseline:** sheru `e37f8f8-dirty`, model `local/qwen-local`
- **Jobs:** `evals/jobs/ablation-005b-on`, `evals/jobs/ablation-005b-off`

## Result

Success difference over 8 tasks: **+8.3 points**, 95% interval +0.0 to +20.8. Verdict: meets the target: the whole interval is above -5 points.

Tokens per solved attempt: 0.44 times the baseline (target: at most 1.10).

| | sheru | sheru |
|---|---|---|
| Attempts | 24 | 24 |
| Success | 50.0% | 41.7% |
| Tokens per solved attempt | 459,715 | 1,041,753 |
| Uncached input tokens | 347,321 | 609,134 |
| Cached input tokens | 5,004,352 | 9,646,720 |
| Output tokens | 164,910 | 161,672 |
| Cost | unknown | unknown |
| Mean agent time | 203.2 s | 252.4 s |
| Mean turns | 22.2 | 32.2 |
| Exceptions | 3 | 3 |

## Excluded

Failures of the setup itself, for both harnesses (fairness rule 6):

- qemu-startup: Harbor's apt-get install got 404s from deb.debian.org before Sheru started, in every attempt of both settings (as in 2a)
- qemu-alpine-ssh: the same apt-get failure

## Per task

| Task | sheru | sheru |
|---|---|---|
| build-cython-ext | ✗ ✗ ✗ | ✗ ✗ ✗ |
| chess-best-move | ✗ ✓ ✗ | ✗ ✗ ✗ |
| configure-git-webserver | ✓ ✗ ✓ | ✗ ✗ ✓ |
| fix-code-vulnerability | ✓ ✓ ✓ | ✓ ✓ ✓ |
| log-summary-date-ranges | ✓ ✓ ✓ | ✓ ✓ ✓ |
| polyglot-c-py | ✗ ✗ ✗ | ✗ ✗ ✗ |
| regex-log | ✗ ✗ ✗ | ✗ ✗ ✗ |
| sqlite-with-gcov | ✓ ✓ ✓ | ✓ ✓ ✓ |

## Exceptions

Counted as failures. Read each transcript before rerunning anything.

- sheru: chess-best-move: AgentTimeoutError
- sheru: regex-log: NonZeroAgentExitCodeError
- sheru: chess-best-move: AgentTimeoutError
- sheru: chess-best-move: AgentTimeoutError
- sheru: chess-best-move: AgentTimeoutError
- sheru: chess-best-move: AgentTimeoutError
