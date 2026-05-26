"""Custom DeepEval metrics for the Trip Planner.

Why DeepEval over RAGAS:
- This is a multi-agent orchestration system, not a pure RAG pipeline.
- DeepEval's G-Eval lets us write domain-specific criteria
  (itinerary coherence, budget accuracy, preference alignment).
- DeepEval natively supports tool-call evaluation and hallucination checks.
- RAGAS excels at RAG retrieval quality — better suited for the memory_agent
  sub-component only, not the full pipeline.
"""
from deepeval.metrics import (
    GEval,
    HallucinationMetric,
    AnswerRelevancyMetric,
    FaithfulnessMetric,
)
from deepeval.test_case import LLMTestCaseParams


# ── Itinerary quality ─────────────────────────────────────────────────────────

def itinerary_coherence_metric(threshold: float = 0.7) -> GEval:
    """Check whether the generated itinerary is logically coherent."""
    return GEval(
        name="ItineraryCoherence",
        criteria=(
            "Evaluate whether the trip itinerary is logically coherent. "
            "Check: (1) days flow in chronological order, "
            "(2) activities are realistic for the destination, "
            "(3) meal plans respect the stated food preferences, "
            "(4) morning/afternoon/evening slots have no scheduling conflicts, "
            "(5) travel times between locations are realistic within a single day."
        ),
        evaluation_params=[LLMTestCaseParams.ACTUAL_OUTPUT],
        threshold=threshold,
    )


def destination_relevance_metric(threshold: float = 0.75) -> GEval:
    """Check that all places/activities are actually at the requested destination."""
    return GEval(
        name="DestinationRelevance",
        criteria=(
            "Evaluate whether every place, attraction, restaurant, and activity "
            "recommended in the plan is physically located at or near the "
            "destination city mentioned in the user query. "
            "Flag any recommendation that seems geographically incorrect."
        ),
        evaluation_params=[LLMTestCaseParams.INPUT, LLMTestCaseParams.ACTUAL_OUTPUT],
        threshold=threshold,
    )


def preference_alignment_metric(threshold: float = 0.7) -> GEval:
    """Check that the plan respects all stated user preferences."""
    return GEval(
        name="PreferenceAlignment",
        criteria=(
            "Evaluate whether the trip plan fully respects the user's stated preferences: "
            "(1) food preference (veg/non-veg/vegan/any), "
            "(2) hotel preference (budget/mid-range/luxury), "
            "(3) travel type (solo/couple/family/business), "
            "(4) places of interest match the requested activities or themes, "
            "(5) luxury vs budget balance is maintained throughout."
        ),
        evaluation_params=[LLMTestCaseParams.INPUT, LLMTestCaseParams.ACTUAL_OUTPUT],
        threshold=threshold,
    )


# ── Budget accuracy ───────────────────────────────────────────────────────────

def budget_accuracy_metric(threshold: float = 0.7) -> GEval:
    """Check that the budget breakdown is internally consistent and within limits."""
    return GEval(
        name="BudgetAccuracy",
        criteria=(
            "Evaluate whether the trip budget is accurate and internally consistent. "
            "Check: (1) transport + hotel + food + activities + misc costs sum to the total, "
            "(2) total estimated cost is within the user's stated budget, "
            "(3) per-person per-day costs are reasonable for the destination and preference tier."
        ),
        evaluation_params=[LLMTestCaseParams.INPUT, LLMTestCaseParams.ACTUAL_OUTPUT],
        threshold=threshold,
    )


# ── Factual accuracy / hallucination ─────────────────────────────────────────

def hallucination_metric(threshold: float = 0.3) -> HallucinationMetric:
    """Detect hallucinated facts (fake hotels, non-existent attractions, wrong prices).

    Lower threshold = stricter (score above threshold means the output is acceptable).
    """
    return HallucinationMetric(threshold=threshold)


# ── Relevance to user query ───────────────────────────────────────────────────

def answer_relevancy_metric(threshold: float = 0.7) -> AnswerRelevancyMetric:
    """Check that the agent's response is relevant to the user's original query."""
    return AnswerRelevancyMetric(threshold=threshold)


# ── Memory agent (RAG component) ──────────────────────────────────────────────

def memory_faithfulness_metric(threshold: float = 0.7) -> FaithfulnessMetric:
    """Check that memory-agent output is faithful to retrieved past-trip context.

    This is the one place where a RAG-style metric applies — the memory_agent
    uses FAISS vector retrieval, so faithfulness to retrieved context matters.
    """
    return FaithfulnessMetric(threshold=threshold)


# ── Orchestrator decision quality ─────────────────────────────────────────────

def orchestrator_decision_metric(threshold: float = 0.7) -> GEval:
    """Check that the orchestrator makes sensible routing decisions."""
    return GEval(
        name="OrchestratorDecisionQuality",
        criteria=(
            "Evaluate whether the orchestrator's routing decision is logical given "
            "the current pipeline state. "
            "Check: (1) the chosen next agent is appropriate for what information is still missing, "
            "(2) retry decisions are justified by actual failures or budget violations, "
            "(3) the orchestrator does not route to END prematurely (before all agents complete), "
            "(4) the reason provided matches the state context."
        ),
        evaluation_params=[LLMTestCaseParams.INPUT, LLMTestCaseParams.ACTUAL_OUTPUT],
        threshold=threshold,
    )


# ── Convenience bundle ────────────────────────────────────────────────────────

def full_pipeline_metrics() -> list:
    """Return all metrics needed to evaluate the end-to-end pipeline output."""
    return [
        itinerary_coherence_metric(),
        destination_relevance_metric(),
        preference_alignment_metric(),
        budget_accuracy_metric(),
        hallucination_metric(),
        answer_relevancy_metric(),
    ]
