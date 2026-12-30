# sheru vs pi

- **Candidate:** sheru `4bb7ac8`, model `local/qwen-local`
- **Baseline:** pi `1.12.0`, model `qwen-local`
- **Jobs:** `evals/jobs/t120-sheru`, `evals/reports/2026-12-29-tier1b-fix1b/raw/fix1b-pi`

## Result

Success difference over 37 tasks: **-2.7 points**, 95% interval -13.5 to +8.1. Verdict: inconclusive: the interval crosses -5 points.

Tokens per solved attempt: 6.78 times the baseline (target: at most 1.10).

| | sheru | pi |
|---|---|---|
| Attempts | 37 | 37 |
| Success | 32.4% | 35.1% |
| Tokens per solved attempt | 2,409,077 | 355,153 |
| Uncached input tokens | 2,344,739 | 819,691 |
| Cached input tokens | 26,012,000 | 3,541,792 |
| Output tokens | 552,185 | 255,504 |
| Cost | unknown | unknown |
| Mean agent time | 516.1 s | 250.6 s |
| Mean turns | 51.2 | n/a |
| Exceptions | 3 | 2 |

## Notes

- Sheru alone, at the 120-turn limit of [proposal 05](../../../docs/proposals/05-stop-sooner-and-chat-tools.md). Pi's results are its run of the night before, in [fix1b](../2026-12-29-tier1b-fix1b/summary.md), at the same version and settings.
- Against Sheru's own run in fix1b, at 200 turns: tokens fell 26%, and no task was lost to the limit. The proposal has the comparison.
- The archived event log of dna-assembly keeps the first 2,000 of its 1.3 million live-output events, from one command stuck printing a warning. The bash tool now limits these.

## Per task

| Task | sheru | pi |
|---|---|---|
| adaptive-rejection-sampler | ✗ | ✗ |
| build-cython-ext | ✗ | ✗ |
| chess-best-move | ✗ | ✗ |
| compile-compcert | ✗ | ✗ |
| configure-git-webserver | ✗ | ✗ |
| constraints-scheduling | ✓ | ✓ |
| count-dataset-tokens | ✓ | ✓ |
| dna-assembly | ✗ | ✗ |
| feal-differential-cryptanalysis | ✗ | ✗ |
| feal-linear-cryptanalysis | ✗ | ✗ |
| fix-code-vulnerability | ✓ | ✓ |
| fix-git | ✓ | ✓ |
| git-leak-recovery | ✗ | ✓ |
| git-multibranch | ✓ | ✓ |
| headless-terminal | ✗ | ✗ |
| hf-model-inference | ✓ | ✓ |
| install-windows-3.11 | ✗ | ✗ |
| llm-inference-batching-scheduler | ✓ | ✗ |
| log-summary-date-ranges | ✗ | ✓ |
| mailman | ✗ | ✗ |
| make-doom-for-mips | ✗ | ✗ |
| modernize-scientific-stack | ✓ | ✓ |
| openssl-selfsigned-cert | ✓ | ✓ |
| overfull-hbox | ✗ | ✗ |
| path-tracing | ✗ | ✗ |
| path-tracing-reverse | ✗ | ✗ |
| polyglot-c-py | ✓ | ✗ |
| protein-assembly | ✗ | ✗ |
| prove-plus-comm | ✓ | ✓ |
| query-optimize | ✗ | ✗ |
| regex-chess | ✗ | ✗ |
| regex-log | ✗ | ✗ |
| rstan-to-pystan | ✗ | ✗ |
| sparql-university | ✗ | ✓ |
| sqlite-with-gcov | ✓ | ✓ |
| video-processing | ✗ | ✗ |
| winning-avg-corewars | ✗ | ✗ |

## Exceptions

Counted as failures. Read each transcript before rerunning anything.

- sheru: compile-compcert: AgentTimeoutError
- sheru: protein-assembly: AgentTimeoutError
- sheru: rstan-to-pystan: AgentTimeoutError
- pi: chess-best-move: AgentTimeoutError
- pi: rstan-to-pystan: AgentTimeoutError
