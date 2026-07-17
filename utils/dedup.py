from collections import deque
from threading import Lock


class MessageDeduplicator:
    def __init__(self, max_size: int) -> None:
        self._ids: deque[str] = deque()
        self._id_set: set[str] = set()
        self._max_size = max_size
        self._lock = Lock()

    def accept(self, message_id: str) -> bool:
        with self._lock:
            if message_id in self._id_set:
                return False

            self._ids.append(message_id)
            self._id_set.add(message_id)

            while len(self._ids) > self._max_size:
                oldest = self._ids.popleft()
                self._id_set.discard(oldest)

            return True
