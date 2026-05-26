"""Trigger PDF generation after orchestrator approval."""
from pdf.pdf_generator import generate_pdf
from state.trip_state import TripPlannerState


def pdf_node(state: TripPlannerState) -> TripPlannerState:
    try:
        file_path = generate_pdf(state)
        pdf_status = {"generated": True, "file_path": file_path, "file_name": file_path.split("\\")[-1].split("/")[-1]}
    except Exception as e:
        pdf_status = {"generated": False, "file_path": "", "file_name": "", "error": str(e)}

    decision = state.get("orchestrator_decision", {})
    completed = list(decision.get("completed_agents", []))
    completed.append("pdf_agent")

    final_output = (
        f"Trip plan for {state.get('trip_preferences', {}).get('destination', 'your destination')} is ready!\n"
        f"PDF saved to: {pdf_status.get('file_path', 'N/A')}"
    )

    return {
        **state,
        "pdf_status": pdf_status,
        "final_output": final_output,
        "orchestrator_decision": {**decision, "completed_agents": completed, "status": "complete"},
    }
