# Plan

A pull request reviewer that runs as a GitHub Action, plus a benchmark that measures whether its comments are any good.

## Phases
1. Core: diff parsing, prompt, strict validation of model output.
2. Providers (Gemini free tier, Claude, replay of recorded answers) and GitHub posting.
3. Benchmark: diffs with planted bugs and clean diffs; precision, recall, noise per clean diff.
4. Real runs comparing strategies (plain, strict, verify), recorded for offline replay.
5. README, CI, publication.

## Rules
- Free to run. Nothing paid is required.
- The diff is untrusted input: the model only produces comments, which are validated; the bot never approves, merges or runs code.
- Published numbers come only from real, recorded model answers.
