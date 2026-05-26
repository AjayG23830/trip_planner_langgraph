"""Central guardrail manager — single entry point for all guardrail checks."""
import logging
from guardrails.input_guardrails import (
    GuardrailResult,
    validate_input,
    validate_trip_preferences,
)
from guardrails.output_guardrails import (
    validate_agent_schema,
    validate_final_plan,
    validate_content_safety,
    validate_weather_conflict,
)

logger = logging.getLogger(__name__)


class GuardrailManager:
    """Orchestrates every guardrail layer in the Trip Planner pipeline.

    Usage pattern:
        gm = guardrail_manager   # module-level singleton

        # before user_input_agent
        result = gm.check_raw_query(user_query)
        if not result.passed: raise ValueError(result.error_messages())

        # after user_input_agent parses prefs
        result = gm.check_trip_preferences(prefs)

        # after each agent responds
        result = gm.check_agent_schema("hotel_agent", hotel_response)

        # before orchestrator routes to END
        result = gm.check_final_plan(state)
    """

    # ── Input layer ──────────────────────────────────────────────────────────

    def check_raw_query(self, user_query: str) -> GuardrailResult:
        """Validate the raw user query before any LLM processing."""
        result = validate_input(user_query)
        self._log("raw_query", result)
        return result

    def check_trip_preferences(self, prefs: dict) -> GuardrailResult:
        """Validate structured trip preferences after user_input_agent parses them."""
        result = validate_trip_preferences(prefs)
        self._log("trip_preferences", result)
        return result

    # ── Agent schema layer ───────────────────────────────────────────────────

    def check_agent_schema(self, agent_name: str, response: dict) -> GuardrailResult:
        """Verify an agent's output contains all required fields."""
        result = validate_agent_schema(agent_name, response)
        self._log(f"schema:{agent_name}", result)
        return result

    # ── Output layer ─────────────────────────────────────────────────────────

    def check_final_plan(self, state: dict) -> GuardrailResult:
        """Run all output guardrails on the assembled trip plan."""
        result = validate_final_plan(state)
        self._log("final_plan", result)
        return result

    def check_weather_conflicts(self, state: dict) -> GuardrailResult:
        """Check for weather vs. activity conflicts in the itinerary."""
        result = validate_weather_conflict(state)
        self._log("weather_conflict", result)
        return result

    def check_content_safety(self, text: str) -> GuardrailResult:
        """Scan LLM output text for PII or inappropriate content."""
        result = validate_content_safety(text)
        self._log("content_safety", result)
        return result

    # ── Composite check ───────────────────────────────────────────────────────

    def check_all_outputs(self, state: dict, itinerary_text: str = "") -> GuardrailResult:
        """Run every output guardrail and merge results into one report."""
        results = [
            validate_final_plan(state),
            validate_weather_conflict(state),
        ]
        if itinerary_text:
            results.append(validate_content_safety(itinerary_text))

        merged_violations = []
        for r in results:
            merged_violations.extend(r.violations)

        passed = not any(v.severity == "error" for v in merged_violations)
        merged = GuardrailResult(passed=passed, violations=merged_violations)
        self._log("all_outputs", merged)
        return merged

    # ── Logging ───────────────────────────────────────────────────────────────

    def _log(self, layer: str, result: GuardrailResult):
        for v in result.errors():
            logger.error("[Guardrail:%s] ERROR — %s", layer, v.message)
        for v in result.warnings():
            logger.warning("[Guardrail:%s] WARNING — %s", layer, v.message)


# Module-level singleton — import and use directly
guardrail_manager = GuardrailManager()
