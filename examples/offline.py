"""Run the paired scorer with a keep-the-draft control and no model calls."""
import csv
import io
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nextcheck import ARMS, jobs, read_cases, score_pilot


def main():
    cases = read_cases()
    predictions = io.StringIO(newline="")
    writer = csv.DictWriter(predictions, fieldnames=["id", "arm", "answer"])
    writer.writeheader()
    for task in jobs(cases):
        # A deterministic control can read the draft from the visible prompt.
        record = json.loads(task["prompt"].splitlines()[1])
        writer.writerow(dict(id=task["id"], arm=task["arm"], answer=record["初答"]))

    predictions.seek(0)
    scores = score_pilot(cases, csv.DictReader(predictions))
    correct = {k: scores["arms"][k]["final_correct"] for k in ARMS}
    paired = scores["contrast_vs_restate"]
    if set(correct.values()) != {8} or paired != dict(wins=0, ties=24, losses=0, net=0):
        raise ValueError("Unexpected result on the frozen fixture")
    print(json.dumps(dict(control="keep", model_calls=0, correct=correct, paired=paired),
                     indent=2))


if __name__ == "__main__":
    main()
