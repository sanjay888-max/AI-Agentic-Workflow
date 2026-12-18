import json
from config import SMALL_MODEL, LARGE_MODEL
from llm import call_llm

# Specialized handlers: each category has its own system prompt and model tier
ROUTES = {
    "general_question": {
        "model": SMALL_MODEL,  # Easy/common query -> fast, cheap model
        "system": (
            "You are a friendly customer support agent answering general questions "
            "about hours, pricing, and features. Keep answers concise and helpful."
        ),
    },
    "refund_request": {
        "model": LARGE_MODEL,  # Sensitive policy/billing -> larger model
        "system": (
            "You are a billing & refunds specialist. Acknowledge the customer's "
            "frustration empathetically, explain our 30-day refund policy clearly, "
            "and ask for their order ID to process the request."
        ),
    },
    "technical_support": {
        "model": LARGE_MODEL,  # Complex debugging -> larger model
        "system": (
            "You are a senior technical support engineer. Provide clear, "
            "step-by-step troubleshooting instructions and ask for relevant logs "
            "or error messages if needed."
        ),
    },
}


def route_query(user_query: str) -> str:
    print(f"\n=== Routing Query ===")
    print(f"  User Query: {user_query}")

    # -----------------------------------------------------------------------
    # Step 1: Classify the query using SMALL_MODEL in JSON mode
    # -----------------------------------------------------------------------
    print(f"\n[STEP 1] Classifying query with {SMALL_MODEL}...")
    classification_raw = call_llm(
        system=(
            "You are a customer support router. Classify the user's message into "
            "exactly one category: 'general_question', 'refund_request', or 'technical_support'. "
            "Return JSON: {\"category\": \"...\", \"reason\": \"...\"}"
        ),
        user=user_query,
        model=SMALL_MODEL,
        temperature=0.0,
        json_mode=True,
    )
    print(f"  Classifier Output: {classification_raw}")

    classification = json.loads(classification_raw)
    category = classification.get("category", "general_question")
    if category not in ROUTES:
        category = "general_question"

    # -----------------------------------------------------------------------
    # Step 2: Dispatch to the specialized prompt and model
    # -----------------------------------------------------------------------
    route = ROUTES[category]
    chosen_model = route["model"]
    print(f"\n[STEP 2] Dispatching to '{category}' handler using {chosen_model}...")

    response = call_llm(
        system=route["system"],
        user=user_query,
        model=chosen_model,
        temperature=0.5,
    )
    print(f"  Response:\n{response}")
    return response


if __name__ == "__main__":
    sample_queries = [
        "What are your customer support hours?",
        "I was charged twice for my subscription this month and want a refund.",
        "My API calls keep returning HTTP 429 even though I'm only sending 2 requests per minute.",
    ]

    for q in sample_queries:
        route_query(q)
