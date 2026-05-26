"""Output guardrails — validate agent outputs before they flow downstream."""
import re
from datetime import datetime
from guardrails.input_guardrails import GuardrailViolation, GuardrailResult


# ── Per-agent required-field registry ─────────────────────────────────────────
_REQUIRED_FIELDS: dict[str, list[str]] = {
    "user_input_agent": ["destination", "start_date", "end_date", "budget_inr", "num_travelers"],
    "weather_agent": ["forecast"],
    "transport_agent": ["flights", "total_cost"],
    "hotel_agent": ["options", "recommended"],
    "places_agent": ["attractions", "restaurants"],
    "budget_agent": ["total_estimated", "within_budget"],
    "itinerary_agent": ["days", "trip_title"],
}

# ── PII patterns to scrub from LLM text outputs ───────────────────────────────
_PII_PATTERNS: dict[str, str] = {
    "credit_card": r"\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b",
    "aadhaar_number": r"\b\d{4}\s\d{4}\s\d{4}\b",
    "indian_mobile": r"\b[6-9]\d{9}\b",
    "email_address": r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b",
    "pan_card": r"\b[A-Z]{5}[0-9]{4}[A-Z]\b",
}


def validate_agent_schema(agent_name: str, response: dict) -> GuardrailResult:
    """Check that an agent's output dict contains all required fields.

    Generates a warning (not error) so missing optional fields don't block flow.
    """
    violations = []
    for field in _REQUIRED_FIELDS.get(agent_name, []):
        if response.get(field) is None:
            violations.append(GuardrailViolation(
                rule=f"missing_field_{field}",
                message=f"[{agent_name}] required field '{field}' is missing or null.",
                severity="warning",
            ))
    passed = not any(v.severity == "error" for v in violations)
    return GuardrailResult(passed=passed, violations=violations)


def validate_final_plan(state: dict) -> GuardrailResult:
    """Run all output guardrails on the assembled trip plan.

    Call this from the orchestrator just before routing to END.
    """
    violations = []
    prefs = state.get("trip_preferences", {})
    itinerary = state.get("itinerary", {})
    budget_summary = state.get("budget_summary", {})
    hotel_data = state.get("hotel_data", {})
    days = itinerary.get("days", [])

    # ── Budget adherence ────────────────────────────────────────────────────────
    total_budget = _to_float(prefs.get("budget_inr"))
    total_estimated = _to_float(budget_summary.get("total_estimated"))
    if total_budget and total_estimated and total_estimated > total_budget * 1.10:
        overage = total_estimated - total_budget
        violations.append(GuardrailViolation(
            rule="budget_exceeded",
            message=(
                f"Estimated cost ₹{total_estimated:,.0f} exceeds budget "
                f"₹{total_budget:,.0f} by ₹{overage:,.0f} (>10% tolerance)."
            ),
            severity="error",
        ))

    # ── Duration consistency ────────────────────────────────────────────────────
    duration_requested = _to_int(prefs.get("duration_days"))
    if duration_requested and days and len(days) != duration_requested:
        violations.append(GuardrailViolation(
            rule="duration_mismatch",
            message=(
                f"Itinerary has {len(days)} days but {duration_requested} were requested."
            ),
            severity="error",
        ))

    # ── Start date consistency ──────────────────────────────────────────────────
    start_date_str = prefs.get("start_date")
    if start_date_str and days:
        first_day_date = days[0].get("date") if days else None
        if first_day_date and first_day_date != start_date_str:
            violations.append(GuardrailViolation(
                rule="start_date_mismatch",
                message=(
                    f"Itinerary day-1 is dated {first_day_date} "
                    f"but the trip starts on {start_date_str}."
                ),
                severity="warning",
            ))

    # ── Empty itinerary ─────────────────────────────────────────────────────────
    if not days:
        violations.append(GuardrailViolation(
            rule="empty_itinerary",
            message="No days found in the generated itinerary.",
            severity="error",
        ))

    # ── Days with no activities ─────────────────────────────────────────────────
    for i, day in enumerate(days):
        has_activities = (
            day.get("morning") or day.get("afternoon") or day.get("evening")
        )
        if not has_activities:
            violations.append(GuardrailViolation(
                rule="empty_day_activities",
                message=f"Day {i + 1} has no activities scheduled.",
                severity="warning",
            ))

    # ── Hotel recommendation missing ────────────────────────────────────────────
    if not hotel_data.get("recommended"):
        violations.append(GuardrailViolation(
            rule="no_hotel_recommendation",
            message="No hotel recommendation in the final plan.",
            severity="warning",
        ))

    # ── Trip title missing ──────────────────────────────────────────────────────
    if not itinerary.get("trip_title"):
        violations.append(GuardrailViolation(
            rule="missing_trip_title",
            message="Itinerary is missing a trip title.",
            severity="warning",
        ))

    passed = not any(v.severity == "error" for v in violations)
    return GuardrailResult(passed=passed, violations=violations)


def validate_content_safety(text: str) -> GuardrailResult:
    """Scan LLM text output for PII or inappropriate content."""
    violations = []
    for name, pattern in _PII_PATTERNS.items():
        if re.search(pattern, text):
            violations.append(GuardrailViolation(
                rule=f"pii_{name}",
                message=f"Output may contain {name.replace('_', ' ')} — review before sharing.",
                severity="warning",
            ))
    passed = not any(v.severity == "error" for v in violations)
    return GuardrailResult(passed=passed, violations=violations)


def validate_weather_conflict(state: dict) -> GuardrailResult:
    """Warn if outdoor-heavy activities are planned on heavy-rain days."""
    violations = []
    weather = state.get("weather_data", {})
    itinerary = state.get("itinerary", {})

    alerts = weather.get("alerts", [])
    days = itinerary.get("days", [])

    rain_keywords = {"heavy rain", "thunderstorm", "cyclone", "flood"}
    outdoor_keywords = {"beach", "trekking", "hiking", "sightseeing", "water sport", "outdoor"}

    for alert in alerts:
        alert_lower = str(alert).lower()
        if any(kw in alert_lower for kw in rain_keywords):
            for day in days:
                all_activities = (
                    " ".join(day.get("morning", []))
                    + " ".join(day.get("afternoon", []))
                    + " ".join(day.get("evening", []))
                ).lower()
                if any(kw in all_activities for kw in outdoor_keywords):
                    violations.append(GuardrailViolation(
                        rule="weather_activity_conflict",
                        message=(
                            f"Day {day.get('day', '?')} has outdoor activities "
                            f"but weather alert: '{alert}'."
                        ),
                        severity="warning",
                    ))
                    break  # one warning per alert is enough

    passed = not any(v.severity == "error" for v in violations)
    return GuardrailResult(passed=passed, violations=violations)


# ── Helpers ──────────────────────────────────────────────────────────────────

def _to_float(value) -> float | None:
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _to_int(value) -> int | None:
    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None
