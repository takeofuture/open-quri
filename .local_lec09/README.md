# Lecture 09: Quri Evaluation Experiments

## Environment

- GitHub Codespaces
- open-quri
- Gemini 3.5 Flash-Lite
- 20 evaluation questions

## Experiments

### Baseline

20 questions evaluated using the original system prompt.

### Implementation

Added one instruction to verify course-specific
requirements against retrieved materials.

| Metric | Before | After |
|---|---:|---:|
| Successful responses | 20 | 20 |
| Average latency (seconds) | 4.34 | 4.27 |
| Input tokens | 342544 | 384947 |
| Output tokens | 7997 | 8040 |
| Tool calls | 47 | 50 |

### Advanced

Removed the additional instruction to shorten the
system prompt.

| Metric | Before | After |
|---|---:|---:|
| Successful responses | 20 | 20 |
| Average latency (seconds) | 4.27 | 4.27 |
| Input tokens | 384947 | 347131 |
| Output tokens | 8040 | 8071 |
| Tool calls | 50 | 45 |

Input token usage decreased by 9.8%.

However, question 17 produced an incorrect answer
because the retrieval process returned material
from the wrong lecture.

The experiment does not establish that shortening
the prompt caused this regression.

## Reproduction

Start the open-quri demo API first.

Run:

    python .local_lec09/run_basic.py
    python .local_lec09/run_implementation.py before
    python .local_lec09/run_implementation.py after
    python .local_lec09/run_advanced.py advanced

Evaluation requires an appropriate API key
and a separately supplied course index.

Raw traces, evaluation responses, course materials,
and credentials are intentionally excluded.
