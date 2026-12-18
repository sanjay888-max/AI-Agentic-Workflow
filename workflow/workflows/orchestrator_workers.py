import json
from concurrent.futures import ThreadPoolExecutor
from config import SMALL_MODEL, LARGE_MODEL
from llm import call_llm


def run_worker(subtask: dict) -> dict:
    """Execute a single dynamically-assigned subtask using SMALL_MODEL."""
    role = subtask["role"]
    instruction = subtask["instruction"]
    output = call_llm(
        system=f"You are a focused research worker acting as: {role}. Be concise (3-4 sentences).",
        user=instruction,
        model=SMALL_MODEL,
        temperature=0.5,
    )
    return {"role": role, "instruction": instruction, "output": output}


def run_orchestrator_workers(task: str) -> str:
    print(f"=== Starting Orchestrator-Workers ===")
    print(f"Task: {task}\n")

    # -----------------------------------------------------------------------
    # Step 1: Orchestrator (LARGE_MODEL) dynamically plans subtasks as JSON
    # -----------------------------------------------------------------------
    print(f"[STEP 1] Orchestrator ({LARGE_MODEL}) planning dynamic subtasks...")
    plan_raw = call_llm(
        system=(
            "You are a lead orchestrator. Break the user's complex task into 2 to 4 "
            "distinct, non-overlapping subtasks for worker agents. "
            "Return JSON: {\"subtasks\": [{\"role\": \"...\", \"instruction\": \"...\"}]}"
        ),
        user=task,
        model=LARGE_MODEL,
        temperature=0.3,
        json_mode=True,
    )
    print(f"  Orchestrator Plan:\n{plan_raw}\n")

    subtasks = json.loads(plan_raw).get("subtasks", [])

    # -----------------------------------------------------------------------
    # Step 2: Spawn a worker LLM call per subtask in parallel
    # -----------------------------------------------------------------------
    print(f"[STEP 2] Running {len(subtasks)} workers in parallel ({SMALL_MODEL})...")
    with ThreadPoolExecutor(max_workers=max(1, len(subtasks))) as executor:
        worker_results = list(executor.map(run_worker, subtasks))

    for i, res in enumerate(worker_results, 1):
        print(f"\n  --- Worker {i}: {res['role']} ---")
        print(f"  Instruction: {res['instruction']}")
        print(f"  Output: {res['output']}")

    # -----------------------------------------------------------------------
    # Step 3: Synthesizer (LARGE_MODEL) merges worker outputs
    # -----------------------------------------------------------------------
    print(f"\n[STEP 3] Synthesizer ({LARGE_MODEL}) merging worker results...")
    combined_notes = "\n\n".join(
        f"### {r['role']}\n{r['output']}" for r in worker_results
    )
    final_report = call_llm(
        system="You are a senior editor. Synthesize the worker notes into one cohesive, well-structured brief.",
        user=f"Original task: {task}\n\nWorker findings:\n{combined_notes}",
        model=LARGE_MODEL,
        temperature=0.5,
    )
    print(f"\n[FINAL SYNTHESIZED OUTPUT]\n{final_report}")
    return final_report


if __name__ == "__main__":
    run_orchestrator_workers(
        "Analyze the pros and cons of migrating a mid-sized Python monolith to microservices, "
        "covering engineering velocity, infrastructure cost, and reliability."
    )
