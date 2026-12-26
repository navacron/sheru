# sheru vs pi

- **Candidate:** sheru `3f51fbb`, model `claude-haiku-5-5`
- **Baseline:** pi `1.12.0`, model `claude-haiku-5-5`
- **Jobs:** `evals/jobs/2b-haiku-sheru`, `evals/jobs/2b-haiku-pi`

## Result

Success difference over 29 tasks: **+4.6 points**, 95% interval -3.4 to +12.6. Verdict: meets the target: the whole interval is above -5 points.

Tokens per solved attempt: 0.62 times the baseline (target: at most 1.10).

| | sheru | pi |
|---|---|---|
| Attempts | 87 | 87 |
| Success | 77.0% | 72.4% |
| Tokens per solved attempt | 500,580 | 801,453 |
| Uncached input tokens | 2,591,150 | 3,906,569 |
| Cached input tokens | 29,233,279 | 44,440,375 |
| Output tokens | 1,714,412 | 2,144,611 |
| Cost | $1.473 | $3.531 |
| Mean agent time | 493.6 s | 493.9 s |
| Mean turns | 13.9 | n/a |
| Exceptions | 13 | 10 |

## Excluded

Failures of the setup itself, for both harnesses (fairness rule 6):

- torch-pipeline-parallelism: its test ran out of its 900 seconds for both harnesses in round 3, and again for both when rerun; in rounds 1 and 2 it took 380 to 620 seconds. Counted, the difference is +5.6 (-3.3 to +13.3)

## What this shows, and what it does not

- **Sheru and Pi did about equally well**, with Sheru ahead by 4.6 points, and the 95% interval runs from 3.4 points behind to 12.6 ahead. This is the first comparison large enough for the interval to exclude a gap of 5 points against Sheru, which is the success half of the [parity target](../../../docs/specs/08-evals.md#what-we-claim).
- **Sheru used fewer tokens:** 0.62 times Pi's per solved attempt, and the reported cost of its attempts was $1.47 against $3.53.
- **It is not a parity claim.** That needs tier 2c, on tasks chosen before it runs, after M6's tuning ([spec 08](../../../docs/specs/08-evals.md#what-we-claim)). One model and 29 tasks, on an ARM Mac emulating x86, are one data point.
- **Versions:** Pi 1.12.0 with its defaults. Sheru's code was the same for every attempt, but its label differs: `3f51fbb` for 81 attempts, and `23e31cc` for the 9 round 3 attempts rerun after the spending limit stopped the first run. Between them only `evals/run_paid.py` changed, to skip finished attempts. The final `torch-pipeline-parallelism` rerun, at `9873681`, is excluded.
- **Cost:** $5.00 as reported by the two harnesses, plus the excluded `torch-pipeline-parallelism` attempts. The runner's cautious estimate, which doubles reported cost, ended at $10.11 of the approved $15.
- **Raw results** are in `raw.tar.xz`, 40 MB, unpacked 212 MB: `tar -xJf raw.tar.xz`.

## Failures, read from the transcripts

Every attempt counts, including attempts that ran out of time. Harbor runs the test even after an agent runs out of time, so an attempt can be both out of time and passed: Sheru had two such passes (`make-doom-for-mips` round 3, `query-optimize` round 1), Pi none. Running out of time and failing: Sheru 11, Pi 10.

**Infrastructure (rule 6).** In round 3, `torch-pipeline-parallelism`'s test ran out of its 900 seconds for both harnesses at once. In rounds 1 and 2 the same test took 380 to 620 seconds, and both agents had finished normally, so the cause was the test's speed under x86 emulation, not either agent. The pair was rerun, and the test ran out of time again for both. So the task is excluded for both. Sheru led on it in rounds 1 and 2 (1 of 2 against 0 of 2), so excluding it lowers Sheru's lead, from +5.6 to +4.6.

**Tasks where the two differ:**

| Task | Sheru | Pi | What happened |
|---|---|---|---|
| `query-optimize` | 1 of 3 | 3 of 3 | Sheru's model checked its answer by running the slow original query, about 3 minutes under emulation. `bash`'s 120-second default stopped it, and when the model ran it in the background with `&` or `nohup` instead, Sheru's `bash` killed it as soon as the command returned. The model then waited for a result that never came, until the task's time ran out. Pi's model never ran the original query: it wrote a solution in 3 to 6 commands. Round 3's failure was different: the answer was correct but not faster than the reference. |
| `protein-assembly` | 0 of 3, out of time | 0 of 3, failed | Both fail; Sheru spends the whole time, Pi gives a wrong answer sooner. |
| `adaptive-rejection-sampler` | 2 of 3 | 0 of 3 | |
| `feal-differential-cryptanalysis` | 3 of 3 | 2 of 3 | |
| `feal-linear-cryptanalysis` | 2 of 3 | 1 of 3 | Pi ran out of time twice. |
| `winning-avg-corewars` | 2 of 3 | 1 of 3 | |
| `rstan-to-pystan` | 3 of 3 | 2 of 3 | Pi ran out of time once. |
| `mailman` | 2 of 3 | 3 of 3 | Sheru ran out of time once. |
| `make-doom-for-mips` | 1 of 3 | 0 of 3 | Sheru's pass came after it ran out of time. |

The remaining tasks tied: 15 passed every attempt for both, `install-windows-3.11` failed every attempt for both, `video-processing` passed once for both, and `compile-compcert`, `dna-assembly` and `headless-terminal` had the same count for both with different attempts passing. `torch-pipeline-parallelism` is excluded, above.

**Context did not limit either harness.** No log shows a context error. Sheru's largest request was 183,481 tokens, on `path-tracing-reverse`, which it passed 3 of 3, against Haiku's window of 1,000,000.

## Finding: background processes

Sheru's `bash` kills the command's whole process group whenever a command ends, as well as on a timeout (`sheru_coding/shell.py`, the `finally` around `_kill_group`). Pi's kills the process tree only on a timeout or a cancel, so `slow-job &` keeps running and the model can poll for it. Pi also sets no default time limit, where Sheru's is 120 seconds.

Sheru's transcripts started background processes in 8 of the 30 tasks. It cost at least one `query-optimize` attempt outright, and probably time in others (`compile-compcert`, `install-windows-3.11`). It is a candidate change with an ablation, not a fix to make now: rule 5 forbids tuning on 2b's tasks, so its effect must be measured on tasks 2b did not use.

## Per task

| Task | sheru | pi |
|---|---|---|
| adaptive-rejection-sampler | ✗ ✓ ✓ | ✗ ✗ ✗ |
| compile-compcert | ✓ ✗ ✗ | ✗ ✗ ✓ |
| constraints-scheduling | ✓ ✓ ✓ | ✓ ✓ ✓ |
| count-dataset-tokens | ✓ ✓ ✓ | ✓ ✓ ✓ |
| dna-assembly | ✗ ✓ ✓ | ✓ ✓ ✗ |
| feal-differential-cryptanalysis | ✓ ✓ ✓ | ✓ ✗ ✓ |
| feal-linear-cryptanalysis | ✓ ✗ ✓ | ✗ ✗ ✓ |
| fix-git | ✓ ✓ ✓ | ✓ ✓ ✓ |
| git-leak-recovery | ✓ ✓ ✓ | ✓ ✓ ✓ |
| git-multibranch | ✓ ✓ ✓ | ✓ ✓ ✓ |
| headless-terminal | ✗ ✓ ✓ | ✓ ✗ ✓ |
| hf-model-inference | ✓ ✓ ✓ | ✓ ✓ ✓ |
| install-windows-3.11 | ✗ ✗ ✗ | ✗ ✗ ✗ |
| llm-inference-batching-scheduler | ✓ ✓ ✓ | ✓ ✓ ✓ |
| mailman | ✓ ✓ ✗ | ✓ ✓ ✓ |
| make-doom-for-mips | ✗ ✗ ✓ | ✗ ✗ ✗ |
| modernize-scientific-stack | ✓ ✓ ✓ | ✓ ✓ ✓ |
| openssl-selfsigned-cert | ✓ ✓ ✓ | ✓ ✓ ✓ |
| overfull-hbox | ✓ ✓ ✓ | ✓ ✓ ✓ |
| path-tracing | ✓ ✓ ✓ | ✓ ✓ ✓ |
| path-tracing-reverse | ✓ ✓ ✓ | ✓ ✓ ✓ |
| protein-assembly | ✗ ✗ ✗ | ✗ ✗ ✗ |
| prove-plus-comm | ✓ ✓ ✓ | ✓ ✓ ✓ |
| query-optimize | ✓ ✗ ✗ | ✓ ✓ ✓ |
| regex-chess | ✓ ✓ ✓ | ✓ ✓ ✓ |
| rstan-to-pystan | ✓ ✓ ✓ | ✓ ✓ ✗ |
| sparql-university | ✓ ✓ ✓ | ✓ ✓ ✓ |
| video-processing | ✗ ✗ ✓ | ✗ ✗ ✓ |
| winning-avg-corewars | ✓ ✗ ✓ | ✓ ✗ ✗ |

## Exceptions

Counted as failures. Read each transcript before rerunning anything.

- sheru: install-windows-3.11: AgentTimeoutError
- sheru: make-doom-for-mips: AgentTimeoutError
- sheru: protein-assembly: AgentTimeoutError
- sheru: query-optimize: AgentTimeoutError
- sheru: compile-compcert: AgentTimeoutError
- sheru: feal-linear-cryptanalysis: AgentTimeoutError
- sheru: make-doom-for-mips: AgentTimeoutError
- sheru: protein-assembly: AgentTimeoutError
- sheru: query-optimize: AgentTimeoutError
- sheru: compile-compcert: AgentTimeoutError
- sheru: mailman: AgentTimeoutError
- sheru: make-doom-for-mips: AgentTimeoutError
- sheru: protein-assembly: AgentTimeoutError
- pi: compile-compcert: AgentTimeoutError
- pi: feal-linear-cryptanalysis: AgentTimeoutError
- pi: install-windows-3.11: AgentTimeoutError
- pi: make-doom-for-mips: AgentTimeoutError
- pi: compile-compcert: AgentTimeoutError
- pi: feal-linear-cryptanalysis: AgentTimeoutError
- pi: install-windows-3.11: AgentTimeoutError
- pi: make-doom-for-mips: AgentTimeoutError
- pi: make-doom-for-mips: AgentTimeoutError
- pi: rstan-to-pystan: AgentTimeoutError
