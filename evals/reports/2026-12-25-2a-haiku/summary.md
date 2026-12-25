# sheru vs pi

- **Candidate:** sheru `067b521`, model `claude-haiku-5-5`
- **Baseline:** pi `1.12.0`, model `claude-haiku-5-5`
- **Jobs:** `evals/jobs/2a-haiku-sheru`, `evals/jobs/2a-haiku-pi`

## Result

Success difference over 8 tasks: **+0.0 points**, 95% interval -50.0 to +50.0. Verdict: inconclusive: the interval crosses -5 points.

Tokens per solved attempt: 0.71 times the baseline (target: at most 1.10).

| | sheru | pi |
|---|---|---|
| Attempts | 8 | 8 |
| Success | 75.0% | 75.0% |
| Tokens per solved attempt | 161,224 | 228,453 |
| Uncached input tokens | 103,393 | 88,191 |
| Cached input tokens | 809,490 | 1,235,236 |
| Output tokens | 54,463 | 47,291 |
| Cost | $0.048 | $0.047 |
| Mean agent time | 69.2 s | 77.1 s |
| Mean turns | 11.0 | n/a |
| Exceptions | 0 | 0 |

## Excluded

Failures of the setup itself, for both harnesses (fairness rule 6):

- qemu-startup: Harbor's apt-get install of curl got 404s from deb.debian.org before either agent started
- qemu-alpine-ssh: the same apt-get failure

## Per task

| Task | sheru | pi |
|---|---|---|
| build-cython-ext | ✗ | ✓ |
| chess-best-move | ✗ | ✓ |
| configure-git-webserver | ✓ | ✗ |
| fix-code-vulnerability | ✓ | ✓ |
| log-summary-date-ranges | ✓ | ✓ |
| polyglot-c-py | ✓ | ✗ |
| regex-log | ✓ | ✓ |
| sqlite-with-gcov | ✓ | ✓ |

## Failure categories

Read from each failed transcript and verifier log.

| Task | Harness | Category | What happened |
|---|---|---|---|
| chess-best-move | Sheru | **Missing capability: image input** | The board is a PNG. Sheru's `read` rejects binary files, so the model rebuilt the position from pixel values, got it wrong and wrote `g2h4`. Pi's `read` passes images to the model and solved it in 36 seconds. Spec 01 lists image input as "Not in v1". |
| build-cython-ext | Sheru | Partial: 10 of 11 hidden tests | Built and installed the package and fixed the NumPy 2 problems. The checker's run of the original test suite, from a fresh clone against the installed package, failed. Sheru had run the tests from its own source tree. The verifier log is cut off before the failing test, so the exact cause is not known. |
| configure-git-webserver | Pi | Model error | The web server answered 404, so it was set up wrong. |
| polyglot-c-py | Pi | Model error: left a build file | `cmain` was left next to `main.py.c`, and the checker expects only the source file. |

## Notes

- **Spend:** $0.095 for these 20 attempts, plus about $0.01 for one Pi attempt in a run stopped after 3 minutes, when the two Harbor processes raced to fill the task cache. Worst-case pricing, used by the spending guard, was $0.48 against the approved $15.
- **Settings:** both use Claude Haiku 5.5 with adaptive thinking at medium effort. Pi uses its catalog's output limit, Sheru the vendor's 128K. Pi 1.12.0 was pinned. Each task ran Sheru and Pi at the same time. The images are x86 and ran under emulation on an ARM Mac.
- **What this run shows:** the setup works end to end for both harnesses, on hosted and local models. Eight tasks and one attempt each cannot separate the harnesses: the interval is ±50 points. The one difference with a clear cause is image input.
