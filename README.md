# ✈️ Multi-Agent Trip Planner using LangGraph

> **Production-Grade Agentic AI System** — 10 Specialized Agents + Orchestrator + Memory + PDF Generator

---

## Architecture Overview

```
START
  └─► Orchestrator Agent (Brain)
        ├─► User Input Agent       — parse trip requirements
        ├─► Memory Agent           — retrieve past preferences (FAISS)
        ├─► Weather Agent          — OpenWeatherMap forecast
        ├─► Transport Agent        — flights / trains (Amadeus API)
        ├─► Hotel Agent            — hotel search (Booking.com API)
        ├─► Places Agent           — attractions (Google Places API)
        ├─► Budget Agent           — cost estimation & optimization
        ├─► Itinerary Agent        — day-wise trip plan
        ├─► Review Agent           — conflict detection & validation
        ├─► Memory Update Agent    — persist trip to vector store
        └─► PDF Agent              — professional PDF report
END
```

The **Orchestrator Agent** controls the entire flow — it decides which agent runs next, handles retries on failures, resolves conflicts (e.g., budget overrun → re-run hotel agent), and approves the final itinerary before triggering PDF generation.

---

## Project Structure

```
trip_planner_langgraph/
├── app.py                    # Streamlit Web UI
├── main.py                   # CLI entry point
├── requirements.txt
├── .env.example
├── config/
│   └── settings.py           # env vars & constants
├── state/
│   └── trip_state.py         # TripPlannerState TypedDict
├── agents/
│   ├── orchestrator_agent.py # 🧠 Brain — routes & validates
│   ├── user_input_agent.py
│   ├── memory_agent.py
│   ├── weather_agent.py
│   ├── transport_agent.py
│   ├── hotel_agent.py
│   ├── places_agent.py
│   ├── budget_agent.py
│   ├── itinerary_agent.py
│   ├── review_agent.py
│   └── pdf_agent.py
├── tools/
│   ├── weather_tool.py       # OpenWeatherMap
│   ├── flight_tool.py        # Amadeus API
│   ├── hotel_tool.py         # Booking.com API
│   ├── places_tool.py        # Google Places API
│   └── calculator_tool.py    # Budget math
├── memory/
│   ├── vector_memory.py      # FAISS vector store
│   └── session_memory.py     # In-process session
├── pdf/
│   └── pdf_generator.py      # ReportLab PDF builder
├── graph/
│   └── workflow.py           # LangGraph StateGraph
└── utils/
    └── helpers.py            # Rich console output
```

---

## State Schema

```python
TripPlannerState = {
    "user_profile":          UserProfile,
    "trip_preferences":      TripPreferences,
    "weather_data":          WeatherData,
    "hotel_data":            HotelData,
    "transport_data":        TransportData,
    "places_data":           PlacesData,
    "budget_summary":        BudgetSummary,
    "itinerary":             Itinerary,
    "review_status":         ReviewStatus,
    "pdf_status":            PDFStatus,
    "orchestrator_decision": OrchestratorDecision,
}
```

---

## Setup

### 1. Create virtual environment
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Mac/Linux
source venv/bin/activate
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure API keys
```bash
cp .env.example .env
# Edit .env and fill in your API keys
```

**Required:**
- `ANTHROPIC_API_KEY` — get from [console.anthropic.com](https://console.anthropic.com)

**Optional (mock data used without them):**
- `OPENWEATHER_API_KEY` — [openweathermap.org](https://openweathermap.org/api)
- `AMADEUS_CLIENT_ID` + `AMADEUS_CLIENT_SECRET` — [developers.amadeus.com](https://developers.amadeus.com)
- `BOOKING_API_KEY` — Booking.com via RapidAPI
- `GOOGLE_PLACES_API_KEY` — [Google Cloud Console](https://console.cloud.google.com)

### 4. Run

**CLI:**
```bash
python main.py
# or with a custom query:
python main.py --query "Plan a 7-day Kerala trip from Mumbai for family of 4, budget ₹80000"
```

**Web UI:**
```bash
streamlit run app.py
```

---

## Sample Output

**Query:** *"Plan a 5-day Goa trip from Bangalore for a couple. Budget ₹30,000. Beach resort, nightlife, seafood, flight preferred."*

The system will:
1. Parse the query and extract structured preferences
2. Retrieve any past similar trips from memory
3. Fetch weather forecast for Goa
4. Search for flights (BLR → GOI and back)
5. Find beach hotels within budget
6. Discover top attractions, restaurants, nightlife
7. Calculate full budget breakdown
8. Build day-wise itinerary (Day 1–5)
9. Review for conflicts (e.g., beach activities vs rain day)
10. Generate a professional PDF report

### PDF Report Sections
| Section | Content |
|---------|---------|
| Cover Page | Destination, dates, travellers, budget |
| Trip Overview | All preferences in one table |
| Weather Forecast | 7-day forecast with alerts |
| Section 1 | Flights (outbound + return) + local transport |
| Section 2 | Hotel details + amenities |
| Section 3 | Day-wise itinerary (morning / afternoon / evening) |
| Section 4 | Budget report with savings tips |
| Section 5 | Packing checklist |
| Section 6 | Emergency contacts + safety tips |

---

## Orchestrator Logic

```
If budget_summary.within_budget == False
  → Re-run hotel_agent (budget hotels) or budget_agent (optimize)

If weather_data has heavy-rain alerts
  → Re-run places_agent (adjust outdoor activities)

If transport_data.flights is empty after 3 retries
  → Re-run transport_agent with train fallback

If review_agent detects conflicts
  → Re-run flagged agents

If review_status.passed == True AND all agents done
  → Run memory_update_agent then pdf_agent → END
```

---

## Technologies Used

| Layer | Technology |
|-------|-----------|
| Agent Framework | LangGraph 0.2+ |
| LLM | Claude (Anthropic) via langchain-anthropic |
| Vector Memory | FAISS (langchain-community) |
| PDF Generation | ReportLab |
| Weather | OpenWeatherMap API |
| Flights | Amadeus API |
| Hotels | Booking.com via RapidAPI |
| Places | Google Places API |
| UI | Streamlit |
| Console | Rich |

---

## Deliverables Checklist

- [x] Architecture Diagram (see above)
- [x] LangGraph Workflow (`graph/workflow.py`)
- [x] Agent Design (10 agents in `agents/`)
- [x] Orchestrator Logic (`agents/orchestrator_agent.py`)
- [x] Tool Design (`tools/`)
- [x] Memory System (`memory/`)
- [x] PDF Generator Module (`pdf/pdf_generator.py`)
- [x] State Schema (`state/trip_state.py`)
- [x] Working Demo (`main.py` CLI + `app.py` Streamlit)
- [x] Final PDF Output (auto-saved to `outputs/pdfs/`)
