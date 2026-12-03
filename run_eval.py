"""
Score Ask Thorne against your answer key (agent/eval_questions.csv).

    python agent/run_eval.py                 # baseline: schema only
    python agent/run_eval.py --notes         # with docs/agent_notes.md
    python agent/run_eval.py --ids 1 2 6     # only some questions

Questions with a blank expected_answer are skipped, so fill in your answer
key first (work each answer out yourself in SQL or DAX).

Scoring:
  - numbers: correct if |agent - expected| <= tolerance (blank tolerance = 0.5% of expected)
  - text:    correct if the expected text appears in the agent's FINAL line (not case sensitive)

Writes output/agent_eval_<mode>.csv with every answer, the SQL the agent ran
and a blank failure_reason column for you to fill in for each miss.
"""

import argparse
import csv
import re
from pathlib import Path

import ask_thorne as agent

EVAL_FILE = Path(__file__).resolve().parent / "eval_questions.csv"


def to_number(text):
    """Pull the first number out of text like '$26,429,876' or '-33.8%'. None if there isn't one."""
    m = re.search(r"-?\d[\d,]*\.?\d*", str(text).replace("$", ""))
    return float(m.group(0).replace(",", "")) if m else None


def score(final, expected, tolerance):
    exp_num = to_number(expected)
    is_number = exp_num is not None and re.fullmatch(r"\s*-?[\d,]*\.?\d+\s*%?\s*", expected)
    if is_number:
        got = to_number(final)
        if got is None:
            return False
        tol = float(tolerance) if tolerance.strip() else abs(exp_num) * 0.005
        return abs(got - exp_num) <= tol
    return expected.strip().lower() in final.strip().lower()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--notes", action="store_true", help="give the agent docs/agent_notes.md")
    parser.add_argument("--ids", nargs="*", help="only run these question ids")
    args = parser.parse_args()

    rows = list(csv.DictReader(open(EVAL_FILE, encoding="utf-8")))
    if args.ids:
        rows = [r for r in rows if r["id"] in args.ids]
    ready = [r for r in rows if r["expected_answer"].strip()]
    skipped = len(rows) - len(ready)
    if skipped:
        print(f"Skipping {skipped} questions with no expected answer yet.")

    client, con = agent.make_client(), agent.load_database()
    mode = "notes" if args.notes else "baseline"
    results = []
    for r in ready:
        print(f"Q{r['id']}: {r['question']}")
        out = agent.ask(client, con, r["question"], use_notes=args.notes, verbose=False)
        ok = score(out["final"], r["expected_answer"], r["tolerance"])
        print(f"   expected {r['expected_answer']} | agent {out['final'] or '(no FINAL line)'} | {'RIGHT' if ok else 'WRONG'}")
        results.append({
            "id": r["id"], "tests": r["tests"], "question": r["question"],
            "expected": r["expected_answer"], "agent_final": out["final"],
            "correct": int(ok), "tool_calls": out["tool_calls"],
            "tokens_in": out["tokens_in"], "tokens_out": out["tokens_out"],
            "agent_sql": "\n---\n".join(out["queries"]), "agent_answer": out["answer"],
            "failure_reason": "",
        })

    if not results:
        return
    agent.OUTPUT.mkdir(exist_ok=True)
    path = agent.OUTPUT / f"agent_eval_{mode}.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        w.writeheader()
        w.writerows(results)

    right = sum(x["correct"] for x in results)
    tokens = sum(x["tokens_in"] + x["tokens_out"] for x in results)
    print(f"\n{mode}: {right}/{len(results)} correct ({right / len(results):.0%}), {tokens:,} tokens total")
    print(f"Details: {path}")


if __name__ == "__main__":
    main()
