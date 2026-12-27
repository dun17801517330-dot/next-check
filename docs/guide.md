# Using Next Check

[Home](../README.md) · [中文方法](../METHOD.md) · [Replication](../replication/README.md)

## What goes where

Start with a task, a recorded draft and a proposed answer with its rationale. Keep the reference answer outside the reviewer's context. The project has two independent paths. The optional planner suggests a check for a single case. The paired pilot varies the review instruction while holding inputs fixed.

```mermaid
flowchart TD
    A["Draft + proposal"] --> B{"Study design"}
    B -->|One case| C["Caller flags → plan()"]
    C -->|Stop| D["Keep decision"]
    C -->|Check| E["prompt() with check"]
    B -->|Paired pilot| F["jobs() · three arms"]
    E --> G["External reviewer"]
    F --> G
    G --> H["Final answer or abstention"]
    D --> I["audit()"]
    H --> I
    J["Independent key"] --> I
    I --> K["Fixes and regressions"]
```

The caller supplies the flags to `plan()`. Complete mandatory checks first. When an optional check can still affect the decision, the rule prioritizes clarifying an ambiguous target (`reframe`), finding a missing fact (`lookup`), then independently checking an inference (`derive`). Otherwise it returns `stop`. This order is a heuristic. A stop decision gives no guarantee of correctness.

```python
from nextcheck import plan, prompt

action = plan(target_unclear=True, missing_fact=False, unchecked_inference=True)
if action != "stop":
    request = prompt("期初 45 箱，入库 18 箱，发走 7 箱。期末有多少箱？",
                     "56", "改为 11，因为 18 减 7 等于 11。", check=action)
    print(request)
```

The core produces text. Your application supplies the reviewer, reference source or calculator. Treat all answer text as untrusted input. JSON formatting preserves field boundaries but cannot prevent a reviewer from following embedded instructions. Do not give a reviewer access to private data, shell execution or side effects simply to score a label.

## Audit your own records

Copy [example.csv](../example.csv) and keep its five headers. Use UTF-8 and one unique ID per matched record. Normalize synonyms, numerical precision and units before scoring. A question with multiple acceptable answers requires an independent grading rule first.

| Column | Meaning |
| --- | --- |
| `id` | Stable task identifier |
| `initial` | Actual first answer in this workflow |
| `proposal` | Reviewer's proposed answer, separate from the rationale |
| `final` | Submitted decision, including a third answer or explicit `?` |
| `gold` | Independent reference label |

Run `python nextcheck.py audit example.csv`. A final `?` scores zero. A blank is an error. Conditional rates are `null` for empty denominators.

| Measure | Calculation | Example |
| --- | --- | ---: |
| `fix_rate` | Corrections / initially wrong | 2/3 |
| `loss_rate` | Regressions / initially correct | 1/3 |
| `coverage` | Non-abstentions / all | 5/6 |
| `final_accuracy` | Correct final answers / all | 4/6 |
| `net_vs_initial` | Fixes − regressions, in questions | +1 |
| `net_vs_accept_all` | Final correct − proposed correct | +1 |

In row 3, draft A and proposal D both fail. Final B earns one fix and one `third_answer_fixes` flag. In row 4, a correct draft B becomes an incorrect D. In row 5, abstaining misses good advice. These flags can overlap. Count each question once in the net result.

## Paired pilot

1. Run `python examples/offline.py` to exercise the scoring path with a deterministic keep-the-draft control.
2. Run `python nextcheck.py export > requests.jsonl` in a UTF-8 shell. Each line has `id`, `arm` and `prompt`. Send only `prompt`, using a fresh context each time. Keep IDs and arm labels in your harness.
3. Store one UTF-8 CSV row per request under the header `id,arm,answer`. Allowed labels are A, B, C, D and an explicit question mark. Record timeouts and malformed responses separately. The scorer rejects duplicates, missing rows and invalid labels.
4. Run `python nextcheck.py score predictions.csv` once all 72 responses are present. The paired unit is one question. Positive `contrast_vs_restate.net` means more questions were correct only in contrast than only in restate. Ties include jointly wrong answers.

| Arm | What changes |
| --- | --- |
| `review` | Review the draft and advice directly |
| `restate` | Restate the task before reviewing |
| `contrast` | Identify a condition that separates answers and check whether the advice tests it |

The primary comparison is contrast versus restate. Direct review is an additional control. All six orders occur four times. The four domains each contain two examples of each draft/proposal pattern (right/wrong, wrong/right, wrong/wrong). Both-right pairs are absent. The public key and intentional balance make these fixtures unsuitable as an unseen benchmark.

For a model comparison, hold model revision, decoding, tools and token caps fixed. Log input and output tokens, wall time, failures, retries and actual cost separately by item and arm. Equal call counts can hide differences in prompt length and generation time. Report paired wins and losses alongside accuracy. Test any tuned policy on new tasks. The pilot does not evaluate the planner.

## Evidence

The earlier studies ask different questions. Their denominators and budgets cannot be pooled. See the [analysis files](../replication/src/) and [full evidence notes](../replication/docs/evidence-v03.md).

### Which questions should switch models?

The [routing study](../replication/docs/transfer-plan.md) uses 6,896 calibration and 7,036 held-out MMLU records across 57 subjects. It ranks subjects on calibration data alone. Every policy has 1,759 switches from Mixtral to GPT-4. Tied subjects receive fractional allocations in expectation. The scores below come from recorded correctness flags.

| Allocation rule | Expected fixes | Expected regressions | Accuracy |
| --- | ---: | ---: | ---: |
| Random | 321.00 | 93.75 | 70.78% |
| Initial error rate | 494.30 | 163.18 | 72.26% |
| Frequency of exactly one model being right | 531.87 | 131.92 | 73.24% |
| Historical net gain | 511.46 | 95.00 | 73.47% |

The net gain rule recovered fewer errors than the disagreement rule, yet it lost fewer correct answers. Their difference was +0.23 percentage points (95% interval −0.19 to +0.66). Intervals use 10,000 within-subject resamples with calibration held fixed. Excluding high-school math was a post hoc sensitivity check. The baseline comparison shrank from +1.21 to +0.28 points. The records do not explain the unusual math scores.

[Estimates](../replication/data/v03/metrics.json) · [Sensitivity](../replication/data/v03/robust.json) · [Figure source](../replication/src/plot_routing.py)

### Does reviewing the same draft help?

In the [public trace audit](../replication/data/v03/external.json), 100 matched math drafts went from 94 to 90 correct after self-review. The calculator workflow started with different drafts on all 100 items. Comparing that workflow's own drafts to its final answers gives 91 to 90, with one regression. Comparing its endpoint to 94 would mix two interventions. For code repair, only failures were eligible and the same tests were reused. Zero observed loss on those tests cannot establish safety on hidden tests.

### What changes when search is deeper?

In the [Gomoku follow-up](../replication/docs/v03-plan.md), vary the search depth at one decision, then resume the same policy. The simple evaluator gained 4.60 score percentage points (T − S). The fitted evaluator gained 3.16 (V − F). Their prespecified difference was +1.44 (95% interval −0.94 to +3.86) across 1,597 reached decisions. Resampling used 400 opening clusters. At 798 deeper searches, allocating by predicted gain scored −0.14 points relative to random (−1.15 to +0.88).

The separate candidate probe preserved the seven available moves. Testing the eighth move changed two decisions, while checking the first choice directly changed six. Neither changed a game score. A later [exhaustive check](../replication/data/v03/opportunity.json) found no escape under the tested rule in those six positions.

### Prior work and scope

The design draws on [selecting computations](https://proceedings.mlr.press/r10/hay12a.html), [self-correction transitions](https://aclanthology.org/2025.acl-long.203/), [revision policies](https://arxiv.org/abs/2609.35832) and [behavioral testing](https://aclanthology.org/2020.acl-main.442/). This repository contributes the paired audit, controlled fixtures, replay studies and reanalyses. Whether the discriminating-condition instruction improves accuracy at a matched cost remains open. The project makes no claim of model training, general capability gains or a human cognitive mechanism.
