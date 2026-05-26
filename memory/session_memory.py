import json
from typing import Dict, Any, List


class SessionMemory:
    """In-process session memory for the current planning run."""

    def __init__(self):
        self._store: Dict[str, Any] = {}
        self._conversation: List[Dict] = []

    def set(self, key: str, value: Any):
        self._store[key] = value

    def get(self, key: str, default=None):
        return self._store.get(key, default)

    def update(self, data: Dict[str, Any]):
        self._store.update(data)

    def add_message(self, role: str, content: str):
        self._conversation.append({"role": role, "content": content})

    def get_conversation(self) -> List[Dict]:
        return self._conversation.copy()

    def clear(self):
        self._store.clear()
        self._conversation.clear()

    def snapshot(self) -> Dict:
        return {"store": self._store.copy(), "conversation": self._conversation.copy()}
