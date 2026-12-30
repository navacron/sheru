# sheru vs pi

- **Candidate:** sheru `acc5bf8`, model `local/qwen-local`
- **Baseline:** pi `1.12.0`, model `qwen-local`
- **Jobs:** `evals/jobs/think37-sheru`, `evals/reports/2026-12-29-tier1b-fix1b/raw/fix1b-pi`

## Result

Success difference over 37 tasks: **+13.5 points**, 95% interval +2.7 to +24.3. Verdict: meets the target: the whole interval is above -5 points.

Tokens per solved attempt: 3.23 times the baseline (target: at most 1.10).

| | sheru | pi |
|---|---|---|
| Attempts | 37 | 37 |
| Success | 48.6% | 35.1% |
| Tokens per solved attempt | 1,148,591 | 355,153 |
| Uncached input tokens | 1,725,288 | 819,691 |
| Cached input tokens | 18,296,960 | 3,541,792 |
| Output tokens | 652,394 | 255,504 |
| Cost | unknown | unknown |
| Mean agent time | 583.5 s | 250.6 s |
| Mean turns | 37.2 | n/a |
| Exceptions | 5 | 2 |

## Notes

- Sheru with thinking sent back to the server ([proposal 06](../../../docs/proposals/06-send-thinking-back.md)). Pi's results are its run of 2026-12-29 in [fix1b](../2026-12-29-tier1b-fix1b/summary.md), at the same version and settings.
- Harbor records no tokens for runs that time out; this report counts Sheru's from its own log. Its five timeouts used 2.7M tokens.
- One attempt per task, on one night.

## Per task

| Task | sheru | pi |
|---|---|---|
| adaptive-rejection-sampler | ✗ | ✗ |
| build-cython-ext | ✓ | ✗ |
| chess-best-move | ✓ | ✗ |
| compile-compcert | ✗ | ✗ |
| configure-git-webserver | ✗ | ✗ |
| constraints-scheduling | ✓ | ✓ |
| count-dataset-tokens | ✓ | ✓ |
| dna-assembly | ✗ | ✗ |
| feal-differential-cryptanalysis | ✗ | ✗ |
| feal-linear-cryptanalysis | ✗ | ✗ |
| fix-code-vulnerability | ✓ | ✓ |
| fix-git | ✓ | ✓ |
| git-leak-recovery | ✓ | ✓ |
| git-multibranch | ✓ | ✓ |
| headless-terminal | ✓ | ✗ |
| hf-model-inference | ✓ | ✓ |
| install-windows-3.11 | ✗ | ✗ |
| llm-inference-batching-scheduler | ✗ | ✗ |
| log-summary-date-ranges | ✓ | ✓ |
| mailman | ✗ | ✗ |
| make-doom-for-mips | ✗ | ✗ |
| modernize-scientific-stack | ✓ | ✓ |
| openssl-selfsigned-cert | ✓ | ✓ |
| overfull-hbox | ✗ | ✗ |
| path-tracing | ✗ | ✗ |
| path-tracing-reverse | ✗ | ✗ |
| polyglot-c-py | ✗ | ✗ |
| protein-assembly | ✗ | ✗ |
| prove-plus-comm | ✓ | ✓ |
| query-optimize | ✗ | ✗ |
| regex-chess | ✗ | ✗ |
| regex-log | ✓ | ✗ |
| rstan-to-pystan | ✗ | ✗ |
| sparql-university | ✓ | ✓ |
| sqlite-with-gcov | ✓ | ✓ |
| video-processing | ✓ | ✗ |
| winning-avg-corewars | ✗ | ✗ |

## Exceptions

Counted as failures. Read each transcript before rerunning anything.

- sheru: adaptive-rejection-sampler: AgentTimeoutError
- sheru: build-cython-ext: AgentTimeoutError
- sheru: compile-compcert: AgentTimeoutError
- sheru: protein-assembly: AgentTimeoutError
- sheru: rstan-to-pystan: AgentTimeoutError
- pi: chess-best-move: AgentTimeoutError
- pi: rstan-to-pystan: AgentTimeoutError
