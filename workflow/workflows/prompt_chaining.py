import json
from config import SMALL_MODEL, LARGE_MODEL
from llm import call_llm

MAX_OUTLINE_RETRIES = 2


def validate_outline(raw_json: str) -> tuple[bool, dict | None, str]:
    """
    Programmatic gate: checks that the outline is valid JSON,
    contains a 'title' and 'sections' list, and has 3 to 5 sections.
    """
    try:
        data = json.loads(raw_json)
    except json.JSONDecodeError as e:
        return False, None, f"Invalid JSON: {e}"

    if "title" not in data or "sections" not in data:
        return False, None, "JSON must contain 'title' and 'sections' keys."

    sections = data["sections"]
    if not isinstance(sections, list) or not (3 <= len(sections) <= 5):
        return (
            False,
            None,
            f"Expected 3 to 5 sections, got {len(sections) if isinstance(sections, list) else type(sections).__name__}.",
        )

    return True, data, "Outline passed all gate checks."


def run_prompt_chain(topic: str, translate_to: str | None = "Spanish") -> None:
    print(f"=== Starting Prompt Chain for topic: '{topic}' ===")

    # -----------------------------------------------------------------------
    # Step 1: Generate Outline (with programmatic gate + retry)
    # -----------------------------------------------------------------------
    outline_data = None
    for attempt in range(1, MAX_OUTLINE_RETRIES + 1):
        print(f"\n[STEP 1] Generating outline (attempt {attempt}/{MAX_OUTLINE_RETRIES}) using {SMALL_MODEL}...")
        raw_outline = call_llm(
            system=(
                "You are a blog editor. Return a JSON object with keys: "
                "'title' (string) and 'sections' (list of 3 to 5 short section headings)."
            ),
            user=f"Create a blog post outline about: {topic}",
            model=SMALL_MODEL,
            temperature=0.5,
            json_mode=True,
        )
        print(f"  Raw Outline Output:\n{raw_outline}")

        # Programmatic Gate
        print("\n[GATE] Checking outline...")
        passed, parsed, reason = validate_outline(raw_outline)
        print(f"  Gate Result: {'PASS' if passed else 'FAIL'} — {reason}")

        if passed:
            outline_data = parsed
            break

    if outline_data is None:
        print("\n[STOPPED] Outline failed the programmatic gate after retries. Aborting chain.")
        return

    # -----------------------------------------------------------------------
    # Step 2: Write Full Blog Post from the Validated Outline
    # -----------------------------------------------------------------------
    print(f"\n[STEP 2] Writing full blog post using {LARGE_MODEL}...")
    blog_post = call_llm(
        system="You are a clear, engaging technical writer. Write a concise blog post following the provided JSON outline.",
        user=f"Write a short blog post (around 200-300 words) using this outline:\n{json.dumps(outline_data, indent=2)}",
        model=LARGE_MODEL,
        temperature=0.7,
    )
    print(f"  Blog Post Output:\n{blog_post}")

    # -----------------------------------------------------------------------
    # Step 3 (Optional): Translate to another language
    # -----------------------------------------------------------------------
    if translate_to:
        print(f"\n[STEP 3] Translating blog post to {translate_to} using {SMALL_MODEL}...")
        translated = call_llm(
            system=f"You are a professional translator. Translate the following blog post into {translate_to}, preserving formatting.",
            user=blog_post,
            model=SMALL_MODEL,
            temperature=0.3,
        )
        print(f"  Translated Output ({translate_to}):\n{translated}")


if __name__ == "__main__":
    run_prompt_chain(
        topic="Why small, focused AI workflows often beat autonomous agents",
        translate_to="Spanish",
    )
