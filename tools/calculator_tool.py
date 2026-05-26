from langchain_core.tools import tool


@tool
def calculate_trip_budget(
    transport_cost: float,
    hotel_cost_per_night: float,
    num_nights: int,
    food_per_day: float,
    num_days: int,
    activities_per_day: float,
    num_travelers: int,
    misc_percentage: float = 10.0,
) -> dict:
    """Calculate total trip budget with breakdown per category."""
    hotel_total = hotel_cost_per_night * num_nights * (1 if num_travelers <= 2 else num_travelers // 2)
    food_total = food_per_day * num_days * num_travelers
    activities_total = activities_per_day * num_days * num_travelers
    subtotal = transport_cost + hotel_total + food_total + activities_total
    misc = subtotal * (misc_percentage / 100)
    grand_total = subtotal + misc

    return {
        "transport_cost": round(transport_cost, 2),
        "hotel_cost": round(hotel_total, 2),
        "food_cost": round(food_total, 2),
        "activities_cost": round(activities_total, 2),
        "misc_cost": round(misc, 2),
        "total_estimated": round(grand_total, 2),
        "per_person": round(grand_total / num_travelers, 2),
    }


@tool
def check_budget_feasibility(total_budget: float, estimated_cost: float) -> dict:
    """Check if the estimated trip cost is within the user's budget."""
    remaining = total_budget - estimated_cost
    within_budget = remaining >= 0
    utilization_pct = round((estimated_cost / total_budget) * 100, 1)

    savings_tips = []
    if not within_budget:
        overage = abs(remaining)
        savings_tips = [
            f"Budget is over by ₹{overage:,.0f}. Consider these savings:",
            "• Choose budget accommodation instead of mid-range (save ~30%)",
            "• Prefer local street food over restaurants (save ~₹500/day/person)",
            "• Use public transport instead of taxis (save ~₹800/day)",
            "• Book flights 30+ days in advance (save ~20%)",
            "• Visit free attractions like beaches and temples",
        ]

    return {
        "total_budget": total_budget,
        "estimated_cost": estimated_cost,
        "remaining": round(remaining, 2),
        "within_budget": within_budget,
        "utilization_percentage": utilization_pct,
        "savings_tips": savings_tips,
    }
