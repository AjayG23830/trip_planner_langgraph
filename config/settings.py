import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Paths
BASE_DIR = Path(__file__).parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"
PDF_OUTPUT_DIR = OUTPUT_DIR / "pdfs"
MEMORY_DIR = OUTPUT_DIR / "memory"

OUTPUT_DIR.mkdir(exist_ok=True)
PDF_OUTPUT_DIR.mkdir(exist_ok=True)
MEMORY_DIR.mkdir(exist_ok=True)

# LLM
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
LLM_MODEL = "gpt-4o-mini"
LLM_TEMPERATURE = 0.3

# External APIs
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "")
GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY", "")
GOOGLE_PLACES_API_KEY = os.getenv("GOOGLE_PLACES_API_KEY", "")
AMADEUS_CLIENT_ID = os.getenv("AMADEUS_CLIENT_ID", "")
AMADEUS_CLIENT_SECRET = os.getenv("AMADEUS_CLIENT_SECRET", "")
BOOKING_API_KEY = os.getenv("BOOKING_API_KEY", "")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")

# Graph settings
MAX_RETRIES = 3
MAX_ITERATIONS = 15
