"""Evaluation runner for the Trip Planner.

Usage
-----
# Evaluate itinerary output:
    from eval.evaluator import evaluate_itinerary
    result = evaluate_itinerary(user_query, itinerary_dict)
    print(result)

# Evaluate the full pipeline at the end of a run:
    from eval.evaluator import evaluate_full_pipeline
    result = evaluate_full_pipeline(user_query, final_state)

# Run the built-in test suite:
    python -m eval.evaluator
"""
import json
import logging
from deepeval import evaluate
from deepeval.test_case import LLMTestCase
from eval.metrics import (
    itinerary_coherence_metric,
    destination_relevance_metric,
    preference_alignment_metric,
    budget_accuracy_metric,
    hallucination_metric,
    answer_relevancy_metric,
    memory_faithfulness_metric,
    full_pipeline_metrics,
)

logger = logging.getLogger(__name__)


# ── Per-component evaluators ──────────────────────────────────────────────────

def evaluate_itinerary(user_query: str, itinerary_output: dict) -> dict:
    """Evaluate the quality of a generated itinerary.

    Args:
        user_query: The original user request string.
        itinerary_output: The itinerary dict returned by itinerary_agent.

    Returns:
        Summary dict with 'passed', 'scores', and 'failures'.
    """
    test_case = LLMTestCase(
        input=user_query,
        actual_output=json.dumps(itinerary_output, indent=2),
        context=[user_query],
    )
    metrics = [
        itinerary_coherence_metric(),
        destination_relevance_metric(),
        preference_alignment_metric(),
    ]
    return _run_and_summarize([test_case], metrics)


def evaluate_budget(user_query: str, budget_output: dict, budget_inr: float) -> dict:
    """Evaluate the accuracy of the budget plan.

    Args:
        user_query: The original user request string.
        budget_output: The budget_summary dict from budget_agent.
        budget_inr: The total budget stated by the user (for expected output).

    Returns:
        Summary dict with 'passed', 'scores', and 'failures'.
    """
    test_case = LLMTestCase(
        input=user_query,
        actual_output=json.dumps(budget_output, indent=2),
        expected_output=json.dumps({"total_budget_inr": budget_inr}, indent=2),
    )
    return _run_and_summarize([test_case], [budget_accuracy_metric()])


def evaluate_user_input_parsing(user_query: str, parsed_prefs: dict) -> dict:
    """Check that user_input_agent correctly extracted the user's intent.

    Args:
        user_query: The original user request string.
        parsed_prefs: The trip_preferences dict returned by user_input_agent.

    Returns:
        Summary dict.
    """
    test_case = LLMTestCase(
        input=user_query,
        actual_output=json.dumps(parsed_prefs, indent=2),
    )
    return _run_and_summarize([test_case], [answer_relevancy_metric()])


def evaluate_memory_retrieval(
    user_query: str,
    retrieved_context: list[str],
    memory_output: str,
) -> dict:
    """Evaluate the memory agent's RAG retrieval quality.

    This is the one place where faithfulness (RAG-style metric) applies
    because memory_agent performs FAISS vector retrieval.

    Args:
        user_query: The user query used as the search vector.
        retrieved_context: List of retrieved past-trip strings from FAISS.
        memory_output: The text summary produced by memory_agent.

    Returns:
        Summary dict.
    """
    test_case = LLMTestCase(
        input=user_query,
        actual_output=memory_output,
        retrieval_context=retrieved_context,
    )
    return _run_and_summarize([test_case], [memory_faithfulness_metric()])


# ── Full-pipeline evaluator ───────────────────────────────────────────────────

def evaluate_full_pipeline(user_query: str, final_state: dict) -> dict:
    """Run all metrics against the complete pipeline output.

    Args:
        user_query: The original user request string.
        final_state: The TripPlannerState dict at the end of the graph run.

    Returns:
        Summary dict with 'passed', 'overall_score', 'scores', and 'failures'.
    """
    combined_output = {
        "trip_preferences": final_state.get("trip_preferences", {}),
        "itinerary": final_state.get("itinerary", {}),
        "budget_summary": final_state.get("budget_summary", {}),
        "hotel_data": final_state.get("hotel_data", {}),
        "transport_data": final_state.get("transport_data", {}),
        "places_data": final_state.get("places_data", {}),
    }
    context = [json.dumps(final_state.get("trip_preferences", {}), indent=2)]

    test_case = LLMTestCase(
        input=user_query,
        actual_output=json.dumps(combined_output, indent=2),
        context=context,
    )
    summary = _run_and_summarize([test_case], full_pipeline_metrics())

    # Compute overall score as mean of individual metric scores
    if summary["scores"]:
        summary["overall_score"] = round(
            sum(summary["scores"].values()) / len(summary["scores"]), 3
        )
    else:
        summary["overall_score"] = 0.0

    logger.info(
        "Pipeline evaluation complete — overall_score=%.3f passed=%s",
        summary["overall_score"],
        summary["passed"],
    )
    return summary


# ── Internal helper ───────────────────────────────────────────────────────────

def _run_and_summarize(test_cases: list, metrics: list) -> dict:
    """Run DeepEval and return a clean summary dict."""
    results = evaluate(test_cases, metrics, print_results=False)

    summary: dict = {"passed": True, "scores": {}, "failures": []}
    for test_result in results.test_results:
        for md in test_result.metrics_data:
            score = round(md.score, 3) if md.score is not None else 0.0
            summary["scores"][md.name] = score
            if not md.success:
                summary["passed"] = False
                summary["failures"].append({
                    "metric": md.name,
                    "score": score,
                    "reason": md.reason or "No reason provided",
                })
    return summary


# ── CLI runner ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    from eval.test_cases import run_all_tests
    run_all_tests()
