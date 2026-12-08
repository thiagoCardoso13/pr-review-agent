# PR Review Agent

An LLM reviewer for GitHub pull requests, with a benchmark that asks the question that matters:
**how many of its comments are worth reading?**

[![CI](https://github.com/thiagoCardoso13/pr-review-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/thiagoCardoso13/pr-review-agent/actions/workflows/ci.yml)

## Results (real runs, 30 cases, free-tier models)

| Model / strategy | Bugs caught | Precision | Comments per clean diff |
|---|---|---|---|
| gemini-3.5-flash-lite / plain | 17/20 | 77% | 0.20 |
| gemini-3.5-flash-lite / strict | 18/20 | 82% | 0.20 |
| gemini-3.5-flash-lite / verify | 18/20 | 86% | 0.10 |
| gemini-3.1-flash-lite / plain | 18/20 | 55% | 1.00 |
| gemini-3.1-flash-lite / strict | 19/20 | 79% | 0.40 |
| gemini-3.1-flash-lite / verify | 19/20 | 86% | 0.20 |

- **The prompt matters most on the noisier model:** asking only for real defects took
  `3.1-flash-lite` from 1.0 to 0.4 comments per clean diff; the verify pass took it to 0.2.
- **Plain prompting produces nitpicks** such as "remove unnecessary extra blank lines".
- **Some false positives are confidently wrong**, for example a null pointer claimed on
  `value == null || value.isBlank()`.
- **The scorer is strict about location.** Some counted misses describe the right bug (a dictionary
  changed during iteration) but point at the function's first line. The rule was not loosened after
  seeing the results.
- With 20 bugs the 95% intervals overlap widely (see `docs/results-*.json`). These are signals, not a ranking.

## Use it as a GitHub Action

```yaml
name: Review
on: pull_request
permissions:
  contents: read
  pull-requests: write
jobs:
  review:
    runs-on: ubuntu-latest
    steps:
      - uses: thiagoCardoso13/pr-review-agent@main
        with:
          github-token: ${{ secrets.GITHUB_TOKEN }}
          google-api-key: ${{ secrets.GOOGLE_API_KEY }}
```

Pull requests from forks do not receive secrets, so they are not reviewed. Do not switch to
`pull_request_target` with a checkout of the fork to get around that.

## Run it locally

```bash
pip install -e .
git diff main | prreview diff -        # needs GOOGLE_API_KEY in .env
prreview pr owner/repo 12              # prints; add --post to comment
prreview eval --min-interval 4         # benchmark all strategies
```

## The benchmark

30 small diffs: 20 with one planted bug (injection, off-by-one, leaks, races, missing `await` and
more) and 10 clean changes where the right answer is silence.

| Metric | Meaning |
|---|---|
| Recall | planted bugs with a comment within one line |
| Precision | comments that hit a planted bug, out of all comments |
| Noise | comments per clean diff |

Three strategies are compared: `plain` (just ask), `strict` (ask only for real defects) and
`verify` (a second pass drops comments it cannot support). Answers are recorded, so a run can be
replayed offline with `--replay`.

## Safety

- The diff is untrusted input. The model has no tools and only returns JSON.
- Comments that point outside the diff are dropped; mentions, HTML and images are neutralised.
- The review is always a `COMMENT`: it never approves, requests changes or merges.
- Prompt injection can still silence or skew the reviewer. It does not replace a human review.

## Limits

- The bugs are small and planted by hand, so they are easier than bugs in real pull requests.
- Matching is by location: a comment on the right line for the wrong reason counts as a hit.
- A precision "miss" can be a valid remark that was not the planted bug.
- Large diffs are rejected rather than split.

## Demo

![Review and benchmark results](docs/demo.gif)

[A real review posted by the tool](https://github.com/thiagoCardoso13/pr-review-agent/pull/1) on a deliberately flawed change.
