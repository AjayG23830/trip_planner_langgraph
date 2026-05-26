"""
Multi-Agent Trip Planner — CLI Entry Point
Usage:
    python main.py
    python main.py --query "Plan a 5-day Goa trip from Bangalore for a couple, budget ₹30000"
"""

import argparse
import sys
from graph.workflow import compile_graph
from utils.helpers import print_header, print_orchestrator_decision, print_final_summary, console

DEFAULT_QUERY = (
    "Plan a 5-day Goa trip from Bangalore for a couple. "
    "Budget is ₹30,000. We prefer a beach resort, enjoy nightlife and seafood, "
    "and would like to visit major sightseeing spots. Flight preferred."
)


def run_trip_planner(user_query: str):
    print_header("AI Multi-Agent Trip Planner  |  Powered by LangGraph + Claude")
    console.print(f"\n[bold]User Query:[/bold] {user_query}\n")

    graph = compile_graph()

    initial_state = {
        "messages": [{"role": "user", "content": user_query}],
        "user_profile": {},
        "trip_preferences": {},
        "weather_data": {},
        "hotel_data": {},
        "transport_data": {},
        "places_data": {},
        "budget_summary": {},
        "itinerary": {},
        "review_status": {},
        "pdf_status": {},
        "orchestrator_decision": {"completed_agents": [], "failed_agents": [], "retry_count": 0},
        "errors": [],
        "iteration_count": 0,
        "final_output": "",
    }

    final_state = None
    try:
        for step in graph.stream(initial_state, {"recursion_limit": 30}):
            node_name = list(step.keys())[0]
            node_state = step[node_name]

            if node_name == "orchestrator":
                decision = node_state.get("orchestrator_decision", {})
                next_a = decision.get("next_agent", "?")
                reason = decision.get("reason", "")
                print_orchestrator_decision(reason, next_a)
            else:
                console.print(f"  [green]✓[/green] [bold]{node_name}[/bold] completed")

            final_state = node_state

    except Exception as e:
        console.print(f"\n[red]Error during planning:[/red] {e}")
        raise

    if final_state:
        print_final_summary(final_state)
        return final_state
    return {}


def main():
    parser = argparse.ArgumentParser(description="AI Multi-Agent Trip Planner")
    parser.add_argument("--query", type=str, default=DEFAULT_QUERY, help="Natural language trip planning query")
    args = parser.parse_args()
    run_trip_planner(args.query)


if __name__ == "__main__":
    main()
