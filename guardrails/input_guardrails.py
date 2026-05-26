"""Input guardrails — run before user_input_agent processes any request."""
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional


@dataclass
class GuardrailViolation:
    rule: str
    message: str
    severity: str  # "error" | "warning"


@dataclass
class GuardrailResult:
    passed: bool
    violations: list = field(default_factory=list)  # list[GuardrailViolation]
    sanitized_input: Optional[str] = None

    def errors(self):
        return [v for v in self.violations if v.severity == "error"]

    def warnings(self):
        return [v for v in self.violations if v.severity == "warning"]

    def error_messages(self) -> list:
        return [v.message for v in self.errors()]

    def warning_messages(self) -> list:
        return [v.message for v in self.warnings()]


# ── Prompt injection patterns ──────────────────────────────────────────────────
_INJECTION_PATTERNS = [
    r"ignore\s+(previous|all|above|prior)\s+instructions",
    r"forget\s+(everything|all|previous|your\s+instructions)",
    r"you\s+are\s+now\s+(a|an)",
    r"act\s+as\s+(a\s+)?(different|new|another)",
    r"new\s+persona",
    r"jailbreak",
    r"system\s+prompt",
    r"</?(?:system|user|assistant)>",
    r"\\n\\n###",
    r"\bINSTRUCTIONS\s*:",
    r"\boverride\s+your",
    r"DAN\s+mode",
    r"developer\s+mode",
]

# ── Harmful content patterns ────────────────────────────────────────────────────
_HARMFUL_PATTERNS = [
    r"\b(bomb|explosive|weapon|drug\s+trafficking|smuggling)\b",
    r"\b(hack|phish|scam|fraud|money\s+laundering)\b",
    r"\b(child\s+abuse|trafficking)\b",
]


def validate_input(user_query: str) -> GuardrailResult:
    """Run all guardrails on the raw user query string.

    Call this before user_input_agent processes the query.
    """
    violations = []
    query = user_query.strip()

    # 1. Length guardrail
    if len(query) < 10:
        violations.append(GuardrailViolation(
            rule="query_too_short",
            message="Query is too short. Please describe your trip in more detail.",
            severity="error",
        ))
    if len(query) > 5000:
        violations.append(GuardrailViolation(
            rule="query_too_long",
            message="Query exceeds 5,000 character limit. Please shorten your request.",
            severity="error",
        ))

    # 2. Prompt injection detection
    for pattern in _INJECTION_PATTERNS:
        if re.search(pattern, query, re.IGNORECASE):
            violations.append(GuardrailViolation(
                rule="prompt_injection",
                message="Input contains instruction-override patterns and cannot be processed.",
                severity="error",
            ))
            break

    # 3. Harmful content detection
    for pattern in _HARMFUL_PATTERNS:
        if re.search(pattern, query, re.IGNORECASE):
            violations.append(GuardrailViolation(
                rule="harmful_content",
                message="Input contains content that cannot be processed by this service.",
                severity="error",
            ))
            break

    passed = not any(v.severity == "error" for v in violations)
    return GuardrailResult(passed=passed, violations=violations, sanitized_input=query)


def validate_trip_preferences(prefs: dict) -> GuardrailResult:
    """Validate structured trip preferences extracted by user_input_agent.

    Call this after the LLM has parsed the query into a prefs dict.
    """
    violations = _validate_prefs(prefs)
    passed = not any(v.severity == "error" for v in violations)
    return GuardrailResult(passed=passed, violations=violations)


# ── Internal helpers ──────────────────────────────────────────────────────────

def _validate_prefs(prefs: dict) -> list:
    violations = []

    source = (prefs.get("source") or "").strip().lower()
    destination = (prefs.get("destination") or "").strip().lower()

    # Destination required
    if not destination:
        violations.append(GuardrailViolation(
            rule="missing_destination",
            message="Destination city is required to plan a trip.",
            severity="error",
        ))

    # Source ≠ destination
    if source and destination and source == destination:
        violations.append(GuardrailViolation(
            rule="same_source_destination",
            message=f"Source and destination cannot both be '{source}'.",
            severity="error",
        ))

    # Date validation
    start_str = prefs.get("start_date")
    end_str = prefs.get("end_date")
    if start_str and end_str:
        try:
            start = datetime.strptime(start_str, "%Y-%m-%d").date()
            end = datetime.strptime(end_str, "%Y-%m-%d").date()
            today = date.today()

            if start < today:
                violations.append(GuardrailViolation(
                    rule="past_start_date",
                    message=f"Start date {start_str} is in the past.",
                    severity="error",
                ))
            if end <= start:
                violations.append(GuardrailViolation(
                    rule="invalid_date_range",
                    message="End date must be after start date.",
                    severity="error",
                ))
            duration = (end - start).days
            if duration > 90:
                violations.append(GuardrailViolation(
                    rule="excessive_duration",
                    message=f"Trip duration of {duration} days exceeds the 90-day maximum.",
                    severity="warning",
                ))
        except ValueError:
            violations.append(GuardrailViolation(
                rule="invalid_date_format",
                message="Dates must be in YYYY-MM-DD format.",
                severity="error",
            ))

    # Budget validation
    budget = prefs.get("budget_inr")
    if budget is not None:
        try:
            budget_val = float(budget)
            if budget_val <= 0:
                violations.append(GuardrailViolation(
                    rule="non_positive_budget",
                    message="Budget must be greater than ₹0.",
                    severity="error",
                ))
            elif budget_val < 1000:
                violations.append(GuardrailViolation(
                    rule="budget_too_low",
                    message=f"Budget of ₹{budget_val:,.0f} is likely insufficient for any trip.",
                    severity="warning",
                ))
            elif budget_val > 10_000_000:
                violations.append(GuardrailViolation(
                    rule="budget_unusually_high",
                    message=f"Budget of ₹{budget_val:,.0f} is unusually high — please verify.",
                    severity="warning",
                ))
        except (TypeError, ValueError):
            violations.append(GuardrailViolation(
                rule="invalid_budget",
                message="Budget must be a numeric value in INR.",
                severity="error",
            ))

    # Travelers validation
    num_travelers = prefs.get("num_travelers")
    if num_travelers is not None:
        try:
            n = int(num_travelers)
            if n <= 0:
                violations.append(GuardrailViolation(
                    rule="invalid_travelers_count",
                    message="Number of travelers must be at least 1.",
                    severity="error",
                ))
            elif n > 20:
                violations.append(GuardrailViolation(
                    rule="large_group",
                    message=f"Group size of {n} is large — group booking support may be limited.",
                    severity="warning",
                ))
        except (TypeError, ValueError):
            violations.append(GuardrailViolation(
                rule="invalid_travelers_type",
                message="Number of travelers must be an integer.",
                severity="error",
            ))

    return violations
