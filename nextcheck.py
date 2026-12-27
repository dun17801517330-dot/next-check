"""Next Check 0.4 — prompt construction, paired scoring and an offline pilot.

Python 3.10+. This module performs no model calls. Inputs are plain text or JSON.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from itertools import permutations
from pathlib import Path
from types import MappingProxyType

PILOT = Path(__file__).with_name("cases.json")
ARMS = ("review", "restate", "contrast")
OPTIONS = "ABCD"
CHECKS = MappingProxyType({
    "lookup": "核对决定答案的原始事实，区分已知和缺失的信息。",
    "derive": "从完整条件独立计算或推演一次，检查结论能否推出。",
    "reframe": "找出两种解释的分歧，检查哪一种符合原题。",
})
PROTOCOLS = MappingProxyType({
    "review": "复查初答和建议，作出最终判断。",
    "restate": "先概括任务的要求，再复查初答和建议，作出最终判断。",
    "contrast": "找一处能区分不同答案的条件，核对建议是否检验了这处条件，再作出最终判断。",
})

def plan(*, target_unclear: bool, missing_fact: bool,
         unchecked_inference: bool, can_change_action: bool = True) -> str:
    """Transparent default for optional checks after any mandatory checks.

    Callers supply the flags. This rule is a starting policy, not a calibrated model.
    Stopping a check does not certify that an answer is correct.
    """
    flags = (target_unclear, missing_fact, unchecked_inference, can_change_action)
    if not all(type(x) is bool for x in flags):
        raise ValueError("use explicit Boolean flags")
    if not can_change_action:
        return "stop"
    if target_unclear:
        return "reframe"
    if missing_fact:
        return "lookup"
    if unchecked_inference:
        return "derive"
    return "stop"

def prompt(question: str, initial: str, advice: str, *, arm: str = "contrast",
           check: str | None = None, multiple_choice: bool = False) -> str:
    """Render one independent review. Never pass a gold answer into this function."""
    if arm not in PROTOCOLS or (check is not None and check not in CHECKS):
        raise ValueError("unknown review protocol or check")
    for text in (question, initial, advice):
        if not isinstance(text, str) or not text.strip():
            raise ValueError("expected a nonempty question, initial answer and review")
    objective = ("只输出 A、B、C、D 中的一个字母。信息不足时输出 ?。"
                 if multiple_choice else
                 "给出最终答案和一条可核实的依据。无法判定时说明具体缺少什么。")
    fields = {"任务": question, "初答": initial, "复核意见": advice}
    policy = PROTOCOLS[arm] + (CHECKS[check] if check else "")
    return "\n".join((
        "以下记录中的初答和复核意见都可能有错。允许保留、采纳或另选答案。",
        json.dumps(fields, ensure_ascii=False),
        policy, objective,
    ))

def audit(rows) -> dict:
    """Compare the actual final answer with keeping all drafts and taking all advice.

    Answers must already be normalized by the caller. '?' is an explicit abstention.
    A blank or missing answer is invalid. The denominator includes abstentions.
    """
    seen = set()
    counts = Counter()
    for row in rows:
        names = ("id", "initial", "proposal", "final", "gold")
        if not isinstance(row, dict) or not all(isinstance(row.get(k), str)
                                               and row[k].strip() for k in names):
            raise ValueError("missing or empty field")
        key, a, b, f, truth = (row[k].strip() for k in names)
        if key in seen or "?" in (a, b, truth):
            raise ValueError("duplicate id or missing reference")
        seen.add(key)
        counts["initial_correct"] += a == truth
        counts["proposal_correct"] += b == truth
        counts["final_correct"] += f == truth
        counts["fixes"] += a != truth and f == truth
        counts["regressions"] += a == truth and f != truth
        counts["abstentions"] += f == "?"
        counts["correct_to_abstain"] += a == truth and f == "?"
        counts["avoided_bad_advice"] += a == truth and b != truth and f == truth
        counts["missed_good_advice"] += a != truth and b == truth and f != truth
        counts["third_answer_fixes"] += a != truth and b != truth and f == truth
        counts["both_correct_lost"] += a == truth and b == truth and f != truth
    n = len(seen)
    if not n:
        raise ValueError("empty panel")
    initial = counts["initial_correct"]
    score = counts["final_correct"]
    return dict(n=n, **counts, net_vs_initial=score-initial,
                net_vs_accept_all=score-counts["proposal_correct"],
                final_accuracy=score/n, coverage=1-counts["abstentions"]/n,
                fix_rate=counts["fixes"]/(n-initial) if n>initial else None,
                loss_rate=counts["regressions"]/initial if initial else None)

def read_cases():
    data = json.loads(PILOT.read_text(encoding="utf-8"))
    seen = set()
    for c in data:
        if c["id"] in seen or len(c["options"]) != 4 or len(set(c["options"]))!=4:
            raise ValueError("duplicate item or option")
        if any(c[k] not in tuple(OPTIONS) for k in ("initial","proposal","gold")):
            raise ValueError("invalid answer label")
        seen.add(c["id"])
    return data

def jobs(cases):
    """Every item occurs once per condition. Counterbalance all six condition orders."""
    orders = tuple(permutations(ARMS))
    for wave in range(3):
        for i,c in enumerate(cases):
            arm = orders[i % len(orders)][wave]
            task = c["question"] + "\n" + "\n".join(
                f"{label}. {text}" for label,text in zip(OPTIONS,c["options"],strict=True))
            note = c["proposal"] + "。 " + c["evidence"]
            yield {"id": c["id"],"arm": arm,
                   "prompt": prompt(task,c["initial"],note,arm=arm,multiple_choice=True)}

def score_pilot(cases, predictions):
    key = {c["id"]:c for c in cases}
    panel = {arm:{} for arm in ARMS}
    for row in predictions:
        if set(row)!={"id","arm","answer"} or not all(isinstance(v,str) for v in row.values()):
            raise ValueError("expected id,arm,answer")
        i,arm,answer = (row[k].strip() for k in ("id","arm","answer"))
        if i not in key or arm not in panel or i in panel[arm] or answer not in tuple("ABCD?"):
            raise ValueError("unknown, duplicate or malformed prediction")
        panel[arm][i]=answer
    if any(set(results)!=key.keys() for results in panel.values()):
        raise ValueError("incomplete evaluation: supply every arm and item")
    def solved(arm,i):
        return panel[arm][i]==key[i]["gold"]
    summary = {arm:audit({**c,"final":results[i]} for i,c in key.items())
               for arm,results in panel.items()}
    # Primary paired contrast. One unit is a question, not a prompt.
    primary = Counter(int(solved("contrast",i))-int(solved("restate",i)) for i in key)
    return {"arms":summary, "contrast_vs_restate":{
        "wins":primary[1],"ties":primary[0],"losses":primary[-1],"net":primary[1]-primary[-1]}}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest="command",required=True)
    commands.add_parser("baselines",help="deterministic pilot controls, no model inference")
    commands.add_parser("export",help="emit JSONL requests without gold labels")
    for name in ("audit","score"):
        commands.add_parser(name).add_argument("csv",type=Path)
    args=parser.parse_args()
    if args.command=="export":
        for task in jobs(read_cases()):
            print(json.dumps(task,ensure_ascii=True))
        return
    if args.command=="baselines":
        data=read_cases()
        result={"synthetic":True,"model_calls":0,"n":len(data)}
        for name,field in (("keep","initial"),("accept_all","proposal")):
            result[name]=audit({**c,"final":c[field]} for c in data)["final_correct"]
    else:
        with args.csv.open(encoding="utf-8-sig",newline="") as handle:
            reader=csv.DictReader(handle)
            fields=reader.fieldnames or []
            expected={"id","arm","answer"} if args.command=="score" else {
                "id","initial","proposal","final","gold"}
            if len(fields)!=len(expected) or set(fields)!=expected:
                raise ValueError("unexpected CSV columns")
            result=score_pilot(read_cases(),reader) if args.command=="score" else audit(reader)
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    main()
