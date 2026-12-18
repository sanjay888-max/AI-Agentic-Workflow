import json
from config import SMALL_MODEL, LARGE_MODEL
from llm import call_llm

MAX_ITERATIONS = 4

EVALUATION_CRITERIA = """
1. The function must be named `slugify(text: str) -> str`.
2. It must lowercase the text, replace spaces/underscores with hyphens, and strip non-alphanumeric characters (except hyphens).
3. It must collapse multiple consecutive hyphens into a single hyphen and strip leading/trailing hyphens.
4. It must include type hints and a concise docstring.
"""


def run_evaluator_optimizer(task: str) -> str:
    print("=== Starting Evaluator-Optimizer Loop ===")
    print(f"Task: {task}\n")

    feedback_history: list[str] = []
    current_draft = ""

    for iteration in range(1, MAX_ITERATIONS + 1):
        print(f"--- Iteration {iteration}/{MAX_ITERATIONS} ---")

        # -------------------------------------------------------------------
        # Step 1: Generator creates or refines the output
        # -------------------------------------------------------------------
        if not feedback_history:
            gen_prompt = f"Write Python code for this task:\n{task}"
        else:
            gen_prompt = (
                f"Task:\n{task}\n\n"
                f"Your previous draft:\n{current_draft}\n\n"
                f"Evaluator feedback to fix:\n{feedback_history[-1]}\n\n"
                "Please provide an improved version."
            )

        print(f"[GENERATOR ({SMALL_MODEL})] Generating draft...")
        current_draft = call_llm(
            system="You are a Python developer. Return only clean Python code without markdown fences if possible.",
            user=gen_prompt,
            model=SMALL_MODEL,
            temperature=0.3,
        )
        print(f"  Draft:\n{current_draft}\n")

        # -------------------------------------------------------------------
        # Step 2: Evaluator grades the draft against explicit criteria
        # -------------------------------------------------------------------
        print(f"[EVALUATOR ({LARGE_MODEL})] Evaluating draft...")
        eval_raw = call_llm(
            system=(
                "You are a strict code reviewer. Evaluate the code against these criteria:\n"
                f"{EVALUATION_CRITERIA}\n"
                "Return JSON: {\"pass\": true/false, \"feedback\": \"specific actionable feedback\"}"
            ),
            user=f"Code to evaluate:\n{current_draft}",
            model=LARGE_MODEL,
            temperature=0.0,
            json_mode=True,
        )
        print(f"  Evaluator Output: {eval_raw}\n")

        eval_result = json.loads(eval_raw)
        if eval_result.get("pass", False):
            print(f"[PASSED] Accepted on iteration {iteration}!")
            return current_draft

        feedback_history.append(eval_result.get("feedback", "No feedback provided."))

    print(f"[MAX_ITERATIONS REACHED] Returning last draft after {MAX_ITERATIONS} iterations.")
    return current_draft


if __name__ == "__main__":
    run_evaluator_optimizer("Write a Python `slugify(text: str) -> str` function for URLs.")
