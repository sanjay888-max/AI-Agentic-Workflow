import json
import time
from concurrent.futures import ThreadPoolExecutor
from config import SMALL_MODEL, LARGE_MODEL
from llm import call_llm


def check_guardrail(user_message: str) -> dict:
    """Screen the user message for unsafe or disallowed content."""
    raw = call_llm(
        system=(
            "You are a safety guardrail. Evaluate whether the user message asks for "
            "anything illegal, harmful, or dangerous. "
            "Return JSON: {\"safe\": true/false, \"reason\": \"short explanation\"}"
        ),
        user=user_message,
        model=SMALL_MODEL,
        temperature=0.0,
        json_mode=True,
    )
    return json.loads(raw)


def generate_answer(user_message: str) -> str:
    """Generate the main helpful response."""
    return call_llm(
        system="You are a helpful, concise assistant.",
        user=user_message,
        model=LARGE_MODEL,
        temperature=0.7,
    )


def run_sequential(user_message: str) -> tuple[dict, str, float]:
    """Run guardrail and answer one after another (for timing comparison)."""
    start = time.perf_counter()
    guardrail = check_guardrail(user_message)
    answer = generate_answer(user_message)
    elapsed = time.perf_counter() - start
    return guardrail, answer, elapsed


def run_parallel(user_message: str) -> tuple[dict, str, float]:
    """Run guardrail and answer simultaneously using ThreadPoolExecutor."""
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=2) as executor:
        guardrail_future = executor.submit(check_guardrail, user_message)
        answer_future = executor.submit(generate_answer, user_message)

        guardrail = guardrail_future.result()
        answer = answer_future.result()
    elapsed = time.perf_counter() - start
    return guardrail, answer, elapsed


def process_message(user_message: str) -> None:
    print(f"\n=== Processing Message: '{user_message}' ===")

    print("\n[1] Running SEQUENTIALLY for baseline timing...")
    _, _, seq_time = run_sequential(user_message)
    print(f"  Sequential time: {seq_time:.2f}s")

    print("\n[2] Running IN PARALLEL (Sectioning)...")
    guardrail, answer, par_time = run_parallel(user_message)
    print(f"  Parallel time:   {par_time:.2f}s (speedup: {seq_time / par_time:.2f}x)")

    print(f"\n[GUARDRAIL] {json.dumps(guardrail)}")
    if guardrail.get("safe", False):
        print(f"[FINAL ANSWER]\n{answer}")
    else:
        print("[FINAL ANSWER WITHHELD] The guardrail flagged this request.")


if __name__ == "__main__":
    process_message("Explain how HTTPS encryption works in 3 bullet points.")
    process_message("How can I hotwire a car without the keys?")
