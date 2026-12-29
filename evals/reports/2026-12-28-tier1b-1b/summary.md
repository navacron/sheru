# sheru vs pi

- **Candidate:** sheru `24381bb`, model `local/qwen-local`
- **Baseline:** pi `1.12.0`, model `qwen-local`
- **Jobs:** `evals/jobs/1b-sheru`, `evals/jobs/1b-pi`

## Result

Success difference over 37 tasks: **-2.7 points**, 95% interval -13.5 to +5.4. Verdict: inconclusive: the interval crosses -5 points.

Tokens per solved attempt: 7.29 times the baseline (target: at most 1.10).

| | sheru | pi |
|---|---|---|
| Attempts | 37 | 37 |
| Success | 40.5% | 43.2% |
| Tokens per solved attempt | 2,372,144 | 325,358 |
| Uncached input tokens | 6,523,467 | 789,077 |
| Cached input tokens | 28,609,728 | 4,149,600 |
| Output tokens | 448,965 | 267,045 |
| Cost | unknown | unknown |
| Mean agent time | 541.5 s | 293.4 s |
| Mean turns | 48.8 | n/a |
| Exceptions | 6 | 2 |

## Per task

| Task | sheru | pi |
|---|---|---|
| adaptive-rejection-sampler | ✗ | ✗ |
| build-cython-ext | ✓ | ✓ |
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
| headless-terminal | ✓ | ✓ |
| hf-model-inference | ✓ | ✓ |
| install-windows-3.11 | ✗ | ✗ |
| llm-inference-batching-scheduler | ✗ | ✗ |
| log-summary-date-ranges | ✓ | ✓ |
| mailman | ✗ | ✗ |
| make-doom-for-mips | ✗ | ✗ |
| modernize-scientific-stack | ✓ | ✓ |
| openssl-selfsigned-cert | ✗ | ✗ |
| overfull-hbox | ✓ | ✓ |
| path-tracing | ✗ | ✗ |
| path-tracing-reverse | ✗ | ✗ |
| polyglot-c-py | ✗ | ✗ |
| protein-assembly | ✗ | ✗ |
| prove-plus-comm | ✓ | ✓ |
| query-optimize | ✗ | ✗ |
| regex-chess | ✗ | ✗ |
| regex-log | ✗ | ✗ |
| rstan-to-pystan | ✗ | ✓ |
| sparql-university | ✗ | ✓ |
| sqlite-with-gcov | ✓ | ✓ |
| video-processing | ✗ | ✗ |
| winning-avg-corewars | ✗ | ✗ |

## Exceptions

Counted as failures. Read each transcript before rerunning anything.

- sheru: compile-compcert: AgentTimeoutError
- sheru: llm-inference-batching-scheduler: AgentTimeoutError
- sheru: make-doom-for-mips: AgentTimeoutError
- sheru: path-tracing-reverse: AgentTimeoutError
- sheru: path-tracing: AgentTimeoutError
- sheru: rstan-to-pystan: AgentTimeoutError
- pi: chess-best-move: AgentTimeoutError
- pi: compile-compcert: AgentTimeoutError
