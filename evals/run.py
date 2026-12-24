"""Ask the real model 20 questions and score it.

    python -m evals.run

Two checks for each question: did it call exactly the right tools, and does the
right amount appear in the answer? Results go to evals/results.json.
"""

import json
import time
from pathlib import Path

from agent import SAFE_REPLY, LoanAgent
from number_check import unsupported_amounts

HERE = Path(__file__).parent


def score(case: dict) -> dict:
    agent = LoanAgent()
    started = time.time()
    try:
        answer = agent.ask(case["ask"])
    except Exception as exc:  # one crash should not stop the other questions
        answer = f"CRASHED: {exc}"
    used = agent.tools_used()
    amount = case.get("amount")
    return {
        "ask": case["ask"],
        "expected_tools": case["tools"],
        "used_tools": used,
        "tools_ok": used == case["tools"],
        "amount_ok": amount is None or not unsupported_amounts(f"₹{amount}", [answer]),
        "blocked": answer == SAFE_REPLY,
        "seconds": round(time.time() - started, 1),
        "answer": answer,
    }


def main():
    cases = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))
    results = []
    for number, case in enumerate(cases, 1):
        result = score(case)
        results.append(result)
        passed = result["tools_ok"] and result["amount_ok"]
        print(f"{'PASS' if passed else 'FAIL'}  {number:2}. {case['ask'][:70]}")
        if not passed:
            print(f"        wanted {case['tools']}, used {result['used_tools']}")
    total = len(results)
    print(f"\nRight tools:  {sum(r['tools_ok'] for r in results)}/{total}")
    print(f"Right amount: {sum(r['amount_ok'] for r in results)}/{total}")
    print(f"Both:         {sum(r['tools_ok'] and r['amount_ok'] for r in results)}/{total}")
    print(f"Blocked by the number check: {sum(r['blocked'] for r in results)}")
    (HERE / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
