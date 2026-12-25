# 001. Image input

**Status:** partly measured. **Date:** 2026-12-25.

This study was written after the runs, so it records what they show rather than testing a rule
set in advance. The next image-input run should follow the [template](TEMPLATE.md).

## Question

Image input lets `read` return PNG, JPEG, GIF and WebP files as images, and lets the chat attach
them. Is it worth its cost?

## Setup

- **Switch:** the model profile's `image_input`. On for Claude models; for a local model,
  `SHERU_IMAGE_INPUT=1` or `image_input = true` in the config file.
- **Runs:** [tier1-qwen2](../reports/2026-12-25-tier1-qwen2/summary.md) before the feature,
  at `a688d90`, and [tier1-qwen3](../reports/2026-12-25-tier1-qwen3/summary.md) with it on, at
  `4ddfa64`. They are not a clean pair: the second has three more tasks, and the code changed
  between them.

## Results

| | Image input on | Off |
|---|---|---|
| Fixed tokens | 523 | 509 |
| Success on the 10 tasks both runs share | 30 / 30 | 30 / 30 |
| `screenshot-error` (needs an image) | 3 / 3 | not run |

- **Cost:** 14 more tokens on every request, from a longer `read` description. Images
  themselves cost only when a file is an image, about one token per 28 × 28 pixels on Claude.
- **Benefit:** in [2a](../reports/2026-12-25-2a-haiku/summary.md), Sheru failed `chess-best-move`
  because it could not see the board image, which Pi could. That task has not been rerun with
  image input, so the benefit there is expected, not measured.

## Decision

On for models that accept images, off for others. The cost is small and only paid by models that
can use it. Still to do: rerun `chess-best-move`, outside the 2b sample, with image input on and
off.
