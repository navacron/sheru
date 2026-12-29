# sheru vs pi

- **Candidate:** sheru `c63003c-dirty`, model `local/qwen-local`
- **Baseline:** pi `1.12.0`, model `qwen-local`
- **Jobs:** `evals/jobs/fix1b-sheru`, `evals/jobs/fix1b-pi`

## Result

Success difference over 37 tasks: **+2.7 points**, 95% interval -8.1 to +13.5. Verdict: inconclusive: the interval crosses -5 points.

Tokens per solved attempt: 7.82 times the baseline (target: at most 1.10).

| | sheru | pi |
|---|---|---|
| Attempts | 37 | 37 |
| Success | 37.8% | 35.1% |
| Tokens per solved attempt | 2,776,412 | 355,153 |
| Uncached input tokens | 2,853,709 | 819,691 |
| Cached input tokens | 35,412,544 | 3,541,792 |
| Output tokens | 603,513 | 255,504 |
| Cost | unknown | unknown |
| Mean agent time | 541.0 s | 250.6 s |
| Mean turns | 63.0 | n/a |
| Exceptions | 4 | 2 |

## Per task

| Task | sheru | pi |
|---|---|---|
| adaptive-rejection-sampler | ✗ | ✗ |
| build-cython-ext | ✓ | ✗ |
| chess-best-move | ✗ | ✗ |
| compile-compcert | ✓ | ✗ |
| configure-git-webserver | ✗ | ✗ |
| constraints-scheduling | ✓ | ✓ |
| count-dataset-tokens | ✓ | ✓ |
| dna-assembly | ✗ | ✗ |
| feal-differential-cryptanalysis | ✗ | ✗ |
| feal-linear-cryptanalysis | ✗ | ✗ |
| fix-code-vulnerability | ✗ | ✓ |
| fix-git | ✓ | ✓ |
| git-leak-recovery | ✓ | ✓ |
| git-multibranch | ✓ | ✓ |
| headless-terminal | ✗ | ✗ |
| hf-model-inference | ✓ | ✓ |
| install-windows-3.11 | ✗ | ✗ |
| llm-inference-batching-scheduler | ✓ | ✗ |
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
| regex-log | ✗ | ✗ |
| rstan-to-pystan | ✗ | ✗ |
| sparql-university | ✗ | ✓ |
| sqlite-with-gcov | ✓ | ✓ |
| video-processing | ✗ | ✗ |
| winning-avg-corewars | ✗ | ✗ |

## Exceptions

Counted as failures. Read each transcript before rerunning anything.

- sheru: adaptive-rejection-sampler: AgentTimeoutError
- sheru: chess-best-move: AgentTimeoutError
- sheru: protein-assembly: AgentTimeoutError
- sheru: rstan-to-pystan: AgentTimeoutError
- pi: chess-best-move: AgentTimeoutError
- pi: rstan-to-pystan: AgentTimeoutError
