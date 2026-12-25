# sheru vs pi

- **Candidate:** sheru `4ddfa64`, model `local/qwen-local`
- **Baseline:** pi `1.12.0`, model `qwen-local`
- **Jobs:** `evals/jobs/qwen3-sheru`, `evals/jobs/qwen3-pi`

## Result

Success difference over 13 tasks: **+2.6 points**, 95% interval +0.0 to +7.7. Verdict: meets the target: the whole interval is above -5 points.

Tokens per solved attempt: 0.67 times the baseline (target: at most 1.10).

| | sheru | pi |
|---|---|---|
| Attempts | 39 | 39 |
| Success | 100.0% | 97.4% |
| Tokens per solved attempt | 11,292 | 16,949 |
| Uncached input tokens | 82,694 | 100,208 |
| Cached input tokens | 328,608 | 511,680 |
| Output tokens | 29,076 | 32,186 |
| Cost | unknown | unknown |
| Mean agent time | 12.6 s | 14.3 s |
| Mean turns | 5.1 | n/a |
| Exceptions | 0 | 0 |

## Per task

| Task | sheru | pi |
|---|---|---|
| sheru/add-cli-option | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/big-file-bug | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/config-merge | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/csv-report | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/extract-validation | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/failing-test | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/implement-function | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/incident-triage | ✓ ✓ ✓ | ✗ ✓ ✓ |
| sheru/long-log | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/many-failures | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/pagination-bug | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/rename-across-files | ✓ ✓ ✓ | ✓ ✓ ✓ |
| sheru/screenshot-error | ✓ ✓ ✓ | ✓ ✓ ✓ |

## Notes

- **Image input was on for both harnesses.** Sheru ran with `SHERU_IMAGE_INPUT=1`. Pi ran through [`evals/pi_agent.py`](../../pi_agent.py), which adds `"input": ["text", "image"]` to the settings Harbor writes for a custom server. That is the only change to Pi (fairness rule 7). Both solved `screenshot-error` 3 of 3.
- **Sheru's version label.** 29 Sheru attempts are labelled `4ddfa64` and 10 `4ddfa64-dirty`: chapter files and specs were edited in the checkout during the run. Nothing under `packages/` or `evals/` changed, so the code built and measured was the same in every attempt.
- **The long-context tasks did not fill the window.** Both harnesses avoided reading everything:
  - *incident-triage:* the models pulled each report's "What caused it" section with `awk` or `sed`, instead of reading 59K tokens. One attempt ran `cat` on every report, and Sheru's output cap cut that result. Sheru's largest request was about 17,000 tokens, half the 32,768 window.
  - *many-failures:* both fixed the bugs in a few batched edits, with one or two test runs, and Sheru's largest request was under 7,000 tokens.

  So these tasks show that, here, a capable model with shell tools works around a small window. They do not show what happens when it cannot: the question proposal 01 asked is still open.
- **Pi's one failure came from an unclear instruction.** In incident-triage round 1, Pi wrote `inventory service` where the check expected `inventory`. The instruction said to name the service "as named in the review", and the reviews say "the inventory service". The attempt still counts (rule 6). From version 1.1.0, the instruction asks for the name alone, such as `checkout`.
- **The first 10 tasks** gave the same results as the run without images ([tier1-qwen2](../2026-12-25-tier1-qwen2/summary.md)): 30 of 30 for both.
