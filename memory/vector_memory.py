import json
from pathlib import Path
from typing import List, Dict, Any

from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import FakeEmbeddings
from langchain_core.documents import Document
from config.settings import MEMORY_DIR


class TripMemoryStore:
    """FAISS-backed vector store for persisting user trip preferences and history."""

    INDEX_PATH = MEMORY_DIR / "faiss_index"
    META_PATH = MEMORY_DIR / "trip_history.json"

    def __init__(self):
        self.embeddings = FakeEmbeddings(size=768)
        self.store: FAISS | None = None
        self._load()

    def _load(self):
        if self.INDEX_PATH.exists():
            try:
                self.store = FAISS.load_local(
                    str(self.INDEX_PATH),
                    self.embeddings,
                    allow_dangerous_deserialization=True,
                )
            except Exception:
                self.store = None

    def add_trip(self, user_id: str, trip_data: Dict[str, Any]):
        """Persist a completed trip to the vector store."""
        text = json.dumps(
            {
                "user_id": user_id,
                "destination": trip_data.get("destination", ""),
                "preferences": trip_data.get("trip_preferences", {}),
                "highlights": trip_data.get("itinerary", {}).get("highlights", []),
            },
            ensure_ascii=False,
        )
        doc = Document(page_content=text, metadata={"user_id": user_id, "destination": trip_data.get("destination", "")})

        if self.store is None:
            self.store = FAISS.from_documents([doc], self.embeddings)
        else:
            self.store.add_documents([doc])

        self.store.save_local(str(self.INDEX_PATH))
        self._append_history(user_id, trip_data)

    def get_similar_trips(self, query: str, k: int = 3) -> List[Dict]:
        """Return k most similar past trips by semantic search."""
        if self.store is None:
            return []
        docs = self.store.similarity_search(query, k=k)
        results = []
        for d in docs:
            try:
                results.append(json.loads(d.page_content))
            except json.JSONDecodeError:
                pass
        return results

    def get_user_history(self, user_id: str) -> List[Dict]:
        history = self._load_history()
        return [t for t in history if t.get("user_id") == user_id]

    def _append_history(self, user_id: str, trip_data: Dict):
        history = self._load_history()
        history.append({"user_id": user_id, **trip_data})
        self.META_PATH.write_text(json.dumps(history, indent=2, ensure_ascii=False), encoding="utf-8")

    def _load_history(self) -> List[Dict]:
        if self.META_PATH.exists():
            try:
                return json.loads(self.META_PATH.read_text(encoding="utf-8"))
            except Exception:
                pass
        return []
