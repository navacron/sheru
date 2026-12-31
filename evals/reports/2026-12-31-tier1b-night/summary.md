# sheru vs pi

- **Candidate:** sheru `66f10b1`, model `local/qwen-local`
- **Baseline:** pi `1.12.0`, model `qwen-local`
- **Jobs:** `evals/jobs/night-sheru`, `evals/jobs/night-pi`

## Result

Success difference over 37 tasks: **-5.4 points**, 95% interval -21.6 to +8.1. Verdict: inconclusive: the interval crosses -5 points.

Tokens per solved attempt: 4.05 times the baseline (target: at most 1.10).

| | sheru | pi |
|---|---|---|
| Attempts | 37 | 37 |
| Success | 43.2% | 48.6% |
| Tokens per solved attempt | 1,415,106 | 349,562 |
| Uncached input tokens | 1,814,634 | 1,026,444 |
| Cached input tokens | 20,216,704 | 4,940,992 |
| Output tokens | 610,361 | 324,683 |
| Cost | unknown | unknown |
| Mean agent time | 634.5 s | 267.3 s |
| Mean turns | 39.8 | n/a |
| Exceptions | 5 | 1 |

## Notes

- The same night for both harnesses, from main at `66f10b1`: thinking sent back ([proposal 06](../../../docs/proposals/06-send-thinking-back.md)), no thinking budget, no other tuning.
- **The night before cannot be told apart from this one.** Pi solved 13 then and 18 now, at the same version and settings. Sheru solved 18 then and 16 now. Over both nights Sheru solved 34 of 74 attempts and Pi 31; 21 tasks were solved by Sheru at least once, 19 by Pi.
- **Tasks both solved:** 13, at 3.14 × Pi's tokens. One run makes most of it. On git-multibranch `sshpass` would not install, and Qwen wrote and debugged its own password script over 88 turns, 1.4M tokens; the night before it took 18 turns. Without it, 1.16 ×. The median task is 1.1 ×, and Sheru used fewer tokens on 4 of 13.
- **Failed runs** used 17.6M of Sheru's 22.7M tokens.
- Thinking was on 33% of Sheru's turns after the first and 67% of Pi's.

## Per task

| Task | sheru | pi |
|---|---|---|
| adaptive-rejection-sampler | ✗ | ✗ |
| build-cython-ext | ✗ | ✓ |
| chess-best-move | ✗ | ✗ |
| compile-compcert | ✗ | ✗ |
| configure-git-webserver | ✗ | ✓ |
| constraints-scheduling | ✓ | ✓ |
| count-dataset-tokens | ✗ | ✓ |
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
| llm-inference-batching-scheduler | ✓ | ✗ |
| log-summary-date-ranges | ✓ | ✓ |
| mailman | ✓ | ✗ |
| make-doom-for-mips | ✗ | ✗ |
| modernize-scientific-stack | ✓ | ✓ |
| openssl-selfsigned-cert | ✗ | ✗ |
| overfull-hbox | ✓ | ✗ |
| path-tracing | ✗ | ✗ |
| path-tracing-reverse | ✗ | ✗ |
| polyglot-c-py | ✗ | ✗ |
| protein-assembly | ✗ | ✗ |
| prove-plus-comm | ✓ | ✓ |
| query-optimize | ✗ | ✓ |
| regex-chess | ✗ | ✗ |
| regex-log | ✓ | ✓ |
| rstan-to-pystan | ✗ | ✗ |
| sparql-university | ✓ | ✓ |
| sqlite-with-gcov | ✓ | ✓ |
| video-processing | ✗ | ✓ |
| winning-avg-corewars | ✗ | ✗ |

## Exceptions

Counted as failures. Read each transcript before rerunning anything.

- sheru: compile-compcert: AgentTimeoutError
- sheru: count-dataset-tokens: AgentTimeoutError
- sheru: install-windows-3.11: AgentTimeoutError
- sheru: protein-assembly: AgentTimeoutError
- sheru: rstan-to-pystan: AgentTimeoutError
- pi: compile-compcert: AgentTimeoutError
