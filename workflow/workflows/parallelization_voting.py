import json
from concurrent.futures import ThreadPoolExecutor
from config import SMALL_MODEL
from llm import call_llm

# Configurable threshold: how many "vulnerable: true" votes are needed to flag it
VOTE_THRESHOLD = 2

# Diverse reviewer personas / prompts
REVIEWERS = [
    {
        "name": "Reviewer 1 (OWASP Specialist)",
        "temperature": 0.1,
        "system": (
            "You are an OWASP security auditor. Check the code for injection, "
            "unsafe eval/exec, or auth flaws. "
            "Return JSON: {\"vulnerable\": true/false, \"reason\": \"short explanation\"}"
        ),
    },
    {
        "name": "Reviewer 2 (Python Senior Dev)",
        "temperature": 0.4,
        "system": (
            "You are a senior Python engineer reviewing a PR for security bugs. "
            "Return JSON: {\"vulnerable\": true/false, \"reason\": \"short explanation\"}"
        ),
    },
    {
        "name": "Reviewer 3 (Red-Team Attacker)",
        "temperature": 0.7,
        "system": (
            "You are a penetration tester trying to exploit this code. "
            "Is there a real security vulnerability? "
            "Return JSON: {\"vulnerable\": true/false, \"reason\": \"short explanation\"}"
        ),
    },
]


def cast_vote(reviewer: dict, code_snippet: str) -> dict:
    """Run one reviewer LLM call and return its parsed vote."""
    raw = call_llm(
        system=reviewer["system"],
        user=f"Review this Python code:\n```python\n{code_snippet}\n```",
        model=SMALL_MODEL,
        temperature=reviewer["temperature"],
        json_mode=True,
    )
    result = json.loads(raw)
    return {
        "reviewer": reviewer["name"],
        "vulnerable": bool(result.get("vulnerable", False)),
        "reason": result.get("reason", ""),
    }


def run_voting(code_snippet: str, threshold: int = VOTE_THRESHOLD) -> None:
    print("=== Starting Parallel Voting ===")
    print(f"Code to review:\n{code_snippet}\n")
    print(f"Running {len(REVIEWERS)} reviewers in parallel (threshold = {threshold}/{len(REVIEWERS)})...")

    with ThreadPoolExecutor(max_workers=len(REVIEWERS)) as executor:
        futures = [executor.submit(cast_vote, r, code_snippet) for r in REVIEWERS]
        votes = [f.result() for f in futures]

    yes_votes = 0
    for v in votes:
        verdict = "VULNERABLE" if v["vulnerable"] else "SAFE"
        if v["vulnerable"]:
            yes_votes += 1
        print(f"  - {v['reviewer']}: {verdict} — {v['reason']}")

    flagged = yes_votes >= threshold
    print(f"\n[FINAL DECISION] {yes_votes}/{len(REVIEWERS)} voted VULNERABLE (threshold={threshold})")
    print(f"  Result: {'FLAGGED AS VULNERABLE' if flagged else 'PASSED (SAFE)'}")


if __name__ == "__main__":
    vulnerable_code = '''
import sqlite3

def get_user(username):
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    query = f"SELECT * FROM users WHERE username = '{username}'"
    cursor.execute(query)
    return cursor.fetchone()
'''
    run_voting(vulnerable_code)
