"""Pre-built test cases for each agent and the full pipeline.

Run with:
    python -m eval.test_cases
or via pytest:
    pytest eval/test_cases.py -v
"""
import json
import pytest
from deepeval import assert_test
from deepeval.test_case import LLMTestCase
from eval.metrics import (
    itinerary_coherence_metric,
    destination_relevance_metric,
    preference_alignment_metric,
    budget_accuracy_metric,
    hallucination_metric,
    answer_relevancy_metric,
)

# ── Shared fixtures ───────────────────────────────────────────────────────────

GOA_QUERY = (
    "Plan a 5-day trip to Goa from Bangalore for a couple. "
    "Budget is ₹40,000. Prefer mid-range hotels, non-veg food, "
    "beach activities, and nightlife."
)

MANALI_QUERY = (
    "Plan a 7-day trip to Manali from Delhi for a family of 4. "
    "Budget ₹80,000. We want adventure activities, comfortable hotels, "
    "and vegetarian food."
)

SAMPLE_GOA_ITINERARY = {
    "trip_title": "5-Day Goa Beach Escape",
    "days": [
        {
            "day": 1, "date": "2026-06-15", "theme": "Arrival & North Goa",
            "morning": ["Fly from Bangalore to Goa (1.5 hrs)", "Check in to hotel near Baga Beach"],
            "afternoon": ["Relax at Baga Beach", "Water sports — banana boat, jet ski"],
            "evening": ["Sunset walk at Calangute Beach", "Dinner at Infantaria restaurant"],
            "meals": {"breakfast": "In-flight", "lunch": "Beach shack", "dinner": "Infantaria"},
            "estimated_cost": 5500,
        },
        {
            "day": 2, "date": "2026-06-16", "theme": "Heritage & Forts",
            "morning": ["Visit Fort Aguada", "Old Goa churches"],
            "afternoon": ["Panaji city walk", "Lunch at Viva Panjim"],
            "evening": ["Casino cruise on Mandovi River", "Dinner on cruise"],
            "meals": {"breakfast": "Hotel", "lunch": "Viva Panjim", "dinner": "Cruise"},
            "estimated_cost": 4200,
        },
        {
            "day": 3, "date": "2026-06-17", "theme": "South Goa Serenity",
            "morning": ["Drive to Palolem Beach (1 hr)", "Kayaking"],
            "afternoon": ["Colva Beach visit", "Seafood lunch"],
            "evening": ["Sunset at Agonda Beach", "Beachside bonfire dinner"],
            "meals": {"breakfast": "Hotel", "lunch": "Beach shack", "dinner": "Bonfire"},
            "estimated_cost": 3800,
        },
        {
            "day": 4, "date": "2026-06-18", "theme": "Spice & Waterfalls",
            "morning": ["Dudhsagar Falls visit (2 hrs drive)"],
            "afternoon": ["Spice plantation tour & lunch"],
            "evening": ["Back to North Goa", "Tito's Lane nightlife"],
            "meals": {"breakfast": "Hotel", "lunch": "Spice plantation", "dinner": "Restaurant"},
            "estimated_cost": 4500,
        },
        {
            "day": 5, "date": "2026-06-19", "theme": "Leisure & Departure",
            "morning": ["Souvenir shopping at Anjuna flea market"],
            "afternoon": ["Last beach lunch", "Check-out & travel to airport"],
            "evening": ["Flight back to Bangalore"],
            "meals": {"breakfast": "Hotel", "lunch": "Beach shack", "dinner": "Airport"},
            "estimated_cost": 3000,
        },
    ],
    "highlights": ["Baga Beach", "Fort Aguada", "Dudhsagar Falls", "Tito's Lane"],
    "packing_list": ["sunscreen SPF 50", "swimwear", "light cotton clothes", "waterproof sandals"],
    "tips": ["Book casino cruise in advance", "Rent a scooter for local travel"],
}

SAMPLE_GOA_BUDGET = {
    "transport_cost": 9000,
    "hotel_cost": 12000,
    "food_cost": 7000,
    "activities_cost": 5000,
    "misc_cost": 2000,
    "total_estimated": 35000,
    "within_budget": True,
    "remaining": 5000,
    "savings_tips": ["Book flights early for 20% savings", "Opt for beach shacks over restaurants"],
}

SAMPLE_MANALI_ITINERARY = {
    "trip_title": "7-Day Manali Family Adventure",
    "days": [
        {
            "day": 1, "date": "2026-07-10", "theme": "Arrival",
            "morning": ["Fly from Delhi to Bhuntar (1 hr)", "Drive to Manali (2 hrs)"],
            "afternoon": ["Check in to hotel", "Rest and acclimatize"],
            "evening": ["Mall Road stroll", "Dinner at Johnson's Café"],
            "estimated_cost": 7000,
        },
        {
            "day": 2, "date": "2026-07-11", "theme": "Solang Valley Adventure",
            "morning": ["Drive to Solang Valley (30 min)", "Zorbing and paragliding"],
            "afternoon": ["Atal Tunnel visit", "Picnic lunch"],
            "evening": ["Back to Manali", "Bonfire at hotel"],
            "estimated_cost": 5500,
        },
    ],
    "highlights": ["Rohtang Pass", "Solang Valley", "Hadimba Temple"],
    "packing_list": ["warm jacket", "snow boots", "gloves", "first-aid kit"],
}

# ── Test cases ────────────────────────────────────────────────────────────────

def test_goa_itinerary_coherence():
    """Itinerary should be chronologically ordered with no day conflicts."""
    test_case = LLMTestCase(
        input=GOA_QUERY,
        actual_output=json.dumps(SAMPLE_GOA_ITINERARY, indent=2),
        context=[GOA_QUERY],
    )
    assert_test(test_case, [itinerary_coherence_metric()])


def test_goa_destination_relevance():
    """All places recommended must be in or near Goa."""
    test_case = LLMTestCase(
        input=GOA_QUERY,
        actual_output=json.dumps(SAMPLE_GOA_ITINERARY, indent=2),
        context=[GOA_QUERY],
    )
    assert_test(test_case, [destination_relevance_metric()])


def test_goa_preference_alignment():
    """Plan must respect non-veg food, beach/nightlife, and mid-range hotel preference."""
    test_case = LLMTestCase(
        input=GOA_QUERY,
        actual_output=json.dumps(SAMPLE_GOA_ITINERARY, indent=2),
        context=[GOA_QUERY],
    )
    assert_test(test_case, [preference_alignment_metric()])


def test_goa_budget_accuracy():
    """Budget components must sum correctly and stay within ₹40,000."""
    test_case = LLMTestCase(
        input=GOA_QUERY,
        actual_output=json.dumps(SAMPLE_GOA_BUDGET, indent=2),
        expected_output=json.dumps({"total_budget_inr": 40000}),
    )
    assert_test(test_case, [budget_accuracy_metric()])


def test_goa_no_hallucination():
    """Plan should not contain hallucinated facts about Goa."""
    test_case = LLMTestCase(
        input=GOA_QUERY,
        actual_output=json.dumps(SAMPLE_GOA_ITINERARY, indent=2),
        context=[
            "Goa is a coastal state in western India known for beaches, Portuguese heritage, and nightlife.",
            "Popular beaches: Baga, Calangute, Palolem, Agonda, Colva.",
            "Dudhsagar Falls is a four-tiered waterfall near Mollem, ~2 hrs from Panaji.",
        ],
    )
    assert_test(test_case, [hallucination_metric()])


def test_manali_itinerary_coherence():
    """Manali itinerary must be coherent for a family trip."""
    test_case = LLMTestCase(
        input=MANALI_QUERY,
        actual_output=json.dumps(SAMPLE_MANALI_ITINERARY, indent=2),
        context=[MANALI_QUERY],
    )
    assert_test(test_case, [itinerary_coherence_metric()])


def test_user_input_parsing_relevance():
    """Parsed preferences should be relevant to the original query."""
    parsed_prefs = {
        "source": "bangalore",
        "destination": "goa",
        "start_date": "2026-06-15",
        "end_date": "2026-06-20",
        "duration_days": 5,
        "budget_inr": 40000,
        "num_travelers": 2,
        "travel_type": "couple",
        "hotel_preference": "mid-range",
        "food_preference": "non-veg",
        "transport_preference": "flight",
        "places_of_interest": ["beach", "nightlife"],
        "luxury_vs_budget": "balanced",
    }
    test_case = LLMTestCase(
        input=GOA_QUERY,
        actual_output=json.dumps(parsed_prefs, indent=2),
    )
    assert_test(test_case, [answer_relevancy_metric()])


# ── CLI runner ────────────────────────────────────────────────────────────────

def run_all_tests():
    """Run all test cases and print a summary report."""
    from deepeval import evaluate
    from eval.metrics import full_pipeline_metrics

    print("\n" + "=" * 60)
    print("  Trip Planner — Evaluation Suite")
    print("=" * 60)

    test_cases = [
        LLMTestCase(
            input=GOA_QUERY,
            actual_output=json.dumps(SAMPLE_GOA_ITINERARY, indent=2),
            context=[GOA_QUERY],
        ),
        LLMTestCase(
            input=MANALI_QUERY,
            actual_output=json.dumps(SAMPLE_MANALI_ITINERARY, indent=2),
            context=[MANALI_QUERY],
        ),
    ]
    metrics = [
        itinerary_coherence_metric(),
        destination_relevance_metric(),
        preference_alignment_metric(),
    ]

    results = evaluate(test_cases, metrics)
    print("\nEvaluation complete.")
    return results


if __name__ == "__main__":
    run_all_tests()
