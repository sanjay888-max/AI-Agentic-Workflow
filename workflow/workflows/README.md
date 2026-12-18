# Agentic Workflow Patterns (Groq + Python)

Hands-on implementations of the patterns from Anthropic's ["Building effective agents"](https://www.anthropic.com/research/building-effective-agents), built using only the official `groq` SDK and the Python standard library.

## Setup

```bash
cd workflows
pip install -r requirements.txt
cp .env.example .env
# Edit .env and add your GROQ_API_KEY from https://console.groq.com/keys
```

Models are configured in `config.py`:
- `SMALL_MODEL = "llama-3.1-8b-instant"` (fast/cheap steps)
- `LARGE_MODEL = "llama-3.3-70b-versatile"` (complex reasoning/coding)

---

## 1. Augmented LLM (`01_augmented_llm.py`)
- **What it is:** The foundational building block—an LLM enhanced with tools (`calculator`, `knowledge_lookup`) and in-memory conversation history.
- **When to use it:** Whenever a single LLM needs external data, calculations, or actions to answer accurately.
- **How to run:** `python 01_augmented_llm.py`
- **Experiments:**
  1. Add a 3rd tool (e.g. `get_current_time`) to `TOOLS` and `TOOL_REGISTRY`.
  2. Ask a question that requires **no** tools and observe the direct-answer path.
  3. Swap `SMALL_MODEL` for `LARGE_MODEL` and compare tool-calling reliability.

## 2. Prompt Chaining (`02_prompt_chaining.py`)
- **What it is:** A sequential pipeline of LLM calls where each step processes the previous output, with a programmatic **gate** (`validate_outline`) in between.
- **When to use it:** When a task can be cleanly decomposed into fixed subtasks, trading a little latency for higher accuracy.
- **How to run:** `python 02_prompt_chaining.py`
- **Experiments:**
  1. Break the gate on purpose: change the outline prompt to ask for 7 sections and watch the gate reject it.
  2. Set `translate_to=None` to skip the optional 4th step.
  3. Add a second gate checking the word count of the generated blog post.

## 3. Routing (`03_routing.py`)
- **What it is:** A classifier LLM (`SMALL_MODEL`) labels the input and dispatches it to a specialized system prompt and model tier.
- **When to use it:** When distinct input categories benefit from separate, specialized prompts or different model sizes/costs.
- **How to run:** `python 03_routing.py`
- **Experiments:**
  1. Add a 4th category (e.g. `feature_request`) to the classifier and `ROUTES`.
  2. Send an ambiguous query ("My app crashed and I want my money back") and see how the router classifies it.
  3. Route all categories to `SMALL_MODEL` vs `LARGE_MODEL` and compare quality.

## 4. Parallelization — Sectioning (`04_parallelization_sectioning.py`)
- **What it is:** Running independent subtasks simultaneously (`ThreadPoolExecutor`)—here, a safety guardrail alongside the main answer.
- **When to use it:** When subtasks are independent and running them concurrently reduces total latency.
- **How to run:** `python 04_parallelization_sectioning.py`
- **Experiments:**
  1. Compare the printed sequential vs. parallel timings.
  2. Add a 3rd parallel section (e.g. `extract_keywords`) and see that total time stays roughly equal to the slowest single call.
  3. Test edge-case prompts to see what triggers the guardrail.

## 5. Parallelization — Voting (`05_parallelization_voting.py`)
- **What it is:** Running the same task N times in parallel with diverse prompts/temperatures, then aggregating via a configurable vote threshold.
- **When to use it:** For high-stakes or ambiguous decisions where multiple perspectives increase confidence.
- **How to run:** `python 05_parallelization_voting.py`
- **Experiments:**
  1. Change `VOTE_THRESHOLD` from `2` to `3` (unanimous) or `1` (any flag).
  2. Pass a **safe** parameterized SQLite query and verify all 3 reviewers pass it.
  3. Increase `REVIEWERS` from 3 to 5 with varied temperatures.

## 6. Orchestrator-Workers (`06_orchestrator_workers.py`)
- **What it is:** A central orchestrator LLM dynamically breaks a complex task into subtasks at runtime, spawns worker LLMs in parallel, and synthesizes the results.
- **When to use it:** When you cannot predict the exact subtasks ahead of time (unlike Sectioning).
- **How to run:** `python 06_orchestrator_workers.py`
- **Experiments:**
  1. Give it a very simple task vs. a multi-part task and see how the number of subtasks changes.
  2. Change the worker model from `SMALL_MODEL` to `LARGE_MODEL` and compare synthesis depth.
  3. Add a programmatic check on the orchestrator's JSON plan before spawning workers.

## 7. Evaluator-Optimizer (`07_evaluator_optimizer.py`)
- **What it is:** A Generator LLM produces a draft, an Evaluator LLM grades it against explicit criteria (`{"pass": bool, "feedback": str}`), and feedback loops back until it passes or hits `MAX_ITERATIONS`.
- **When to use it:** When clear evaluation criteria exist and iterative refinement measurably improves output quality.
- **How to run:** `python 07_evaluator_optimizer.py`
- **Experiments:**
  1. Lower `MAX_ITERATIONS` to `1` or `2` and observe early stopping.
  2. Add a stricter criterion to `EVALUATION_CRITERIA` (e.g. "must handle Unicode accents") to force more iterations.
  3. Swap the task to a short English-to-French literary translation.

## 8. Autonomous Agent (`08_autonomous_agent.py`)
- **What it is:** A true agent loop where the LLM decides which tool (`list_dir`, `read_file`, `write_file`, `run_python`) to call each turn, receives real environment feedback, and stops when done.
- **When to use it:** For open-ended tasks where the number of steps cannot be predicted and the model must react to real tool/test output.
- **How to run:** `python 08_autonomous_agent.py` (requires typing `y` to confirm `write_file` / `run_python`).
- **Experiments:**
  1. Deny a `write_file` or `run_python` confirmation (`n`) and watch how the agent adapts.
  2. Lower `MAX_ITERATIONS` to `3` to see the stop condition trigger.
  3. Change the task to something that requires reading an existing file in `./sandbox` first.

---

## Comparison Table

| Workflow | Predictability | Cost / Latency | Best Use Case |
| :--- | :--- | :--- | :--- |
| **01 Augmented LLM** | High | Low–Medium | Single-turn or chat tasks needing tools/memory |
| **02 Prompt Chaining** | Very High | Medium (sequential) | Fixed multi-step pipelines with quality gates |
| **03 Routing** | High | Low (routes to small model) | Multi-category support, triage, model-tiering |
| **04 Sectioning** | Very High | Low (parallel) | Independent subtasks (guardrails + generation) |
| **05 Voting** | High | Medium–High (N× parallel) | High-stakes classification or code/security review |
| **06 Orchestrator-Workers** | Medium | Medium–High | Complex tasks where subtasks aren't known upfront |
| **07 Evaluator-Optimizer** | Medium | Medium–High (loop) | Iterative refinement against clear criteria |
| **08 Autonomous Agent** | Low | High (unbounded loop) | Open-ended coding/research needing real feedback |
