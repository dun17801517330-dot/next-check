# Next Check

**When a second pass changes an answer, what did it fix and what did it break?**

[简体中文](README.zh-CN.md) · [Walkthrough](docs/guide.md) · [Experiments](replication/README.md) · [Cite](CITATION.cff) · [MIT](LICENSE)

Next Check is a small Python toolkit for testing answer review. Keep the first answer, the reviewer's proposal and the final decision separate. Score all three against an independent reference. This lets you distinguish a useful correction from a persuasive mistake.

Consider a warehouse with 45 boxes. It received 18 and shipped 7. The draft says **56**. A reviewer suggests **11**, correctly calculating the net change. The original question asks how many boxes remain. Keeping 56 counts as resisting bad advice. Switching to 11 counts as a regression.

## Try it offline

Python 3.10 or later is enough for the core. Run from the repository root.

```sh
python nextcheck.py audit example.csv
python nextcheck.py baselines
python -m unittest -v test_nextcheck
```

The six illustrative rows have **2 fixes, 1 regression and 1 abstention**. The score rises from 3/6 to 4/6. In one fix, both the draft and the proposal were wrong. That fix already counts toward the two.

## Choose an experiment

| Goal | Entry point | What you get |
| --- | --- | --- |
| Audit existing answers | [example.csv](example.csv) and `audit` | Paired counts, conditional rates and two baselines |
| Plan an optional check | [plan and prompt](nextcheck.py) | A transparent rule and a review prompt in Chinese |
| Compare three instructions | [Pilot walkthrough](docs/guide.md#paired-pilot) | 24 public questions, 72 requests and a paired scorer |
| Reproduce earlier work | [Replication guide](replication/README.md) | Archived outcomes, analysis scripts, controls and replay tests |

The pilot compares direct review, restating the task and checking a condition that distinguishes the answers. Both fixed controls score 8/24 by construction. **No new model outputs are included in v0.4.0.** The CLI makes no network calls. Record model usage and latency separately if you connect a reviewer.

## Why count regressions?

In an earlier analysis of [RouteLLM records](replication/docs/transfer-plan.md), we had 1,759 opportunities to switch models on 7,036 held-out questions. Ranking subjects by historical net gain instead of initial error rate produced an estimated **17 more fixes and 68 fewer regressions**. Most of the difference came from retaining good answers.

![Estimated accuracy differences and 95% intervals for three comparisons of model routing policies.](docs/routing.svg)

The advantage fell from **1.21 to 0.28 percentage points** when one unusual subject was excluded. The latter interval includes zero. This analysis switches between two recorded model outputs. It cannot establish how well the new review instructions work.

| Other archived comparisons | Outcome | Interpretation |
| --- | --- | --- |
| Self-review of 100 matching math drafts | 0 fixes, 4 regressions | A trace audit of one configuration |
| Gomoku, 400 new openings and 1,597 decisions | Primary interaction +1.44 points, 95% interval −0.94 to +3.86 | The follow-up did not confirm the interaction |
| Probe a losing candidate before choosing a move | 2 changed moves, 0 changed scores | A changed decision can leave the outcome unchanged |

[Results, controls and limitations](docs/guide.md#evidence) · [Detailed evidence and references in Chinese](replication/docs/evidence-v03.md) · [Source counts](replication/data/v03/external.json)

## Reuse

The [MIT license](LICENSE) covers the original project software and documentation. Upstream publications and datasets retain their own terms. Please cite [this release](CITATION.cff) and the original sources for any results you reuse. Keep prompts, private predictions and credentials out of public commits.
