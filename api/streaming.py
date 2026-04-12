"""
NexusMind - Streaming Engine
SSE (Server-Sent Events) for real-time communication.
"""

import json
import queue
import threading
from typing import Optional, Dict, Any


class SSEStream:
    """Manages a Server-Sent Events stream for a single client."""

    def __init__(self, stream_id: str):
        self.id = stream_id
        self._queue: queue.Queue = queue.Queue()
        self._active = True
        self._lock = threading.Lock()

    def send(self, event_type: str, data: Any = None) -> None:
        """Send an event to the stream."""
        if not self._active:
            return
        event = {
            "event": event_type,
            "data": data,
            "id": self.id
        }
        with self._lock:
            self._queue.put(event)

    def get_event(self, timeout: float = 30.0) -> Optional[str]:
        """Get the next SSE-formatted event string."""
        try:
            event = self._queue.get(timeout=timeout)
            return f"event: {event['event']}\ndata: {json.dumps(event['data'], ensure_ascii=False)}\nid: {event['id']}\n\n"
        except queue.Empty:
            return None

    def close(self) -> None:
        """Close the stream."""
        self._active = False
        # Drain remaining events
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break

    @property
    def is_active(self) -> bool:
        return self._active


class StreamManager:
    """Manages multiple SSE streams."""

    def __init__(self):
        self._streams: Dict[str, SSEStream] = {}
        self._lock = threading.Lock()

    def create_stream(self, stream_id: str) -> SSEStream:
        """Create a new SSE stream."""
        with self._lock:
            stream = SSEStream(stream_id)
            self._streams[stream_id] = stream
            return stream

    def get_stream(self, stream_id: str) -> Optional[SSEStream]:
        """Get an existing stream."""
        return self._streams.get(stream_id)

    def remove_stream(self, stream_id: str) -> None:
        """Remove and close a stream."""
        with self._lock:
            stream = self._streams.pop(stream_id, None)
            if stream:
                stream.close()

    def broadcast(self, event_type: str, data: Any = None) -> None:
        """Broadcast an event to all active streams."""
        with self._lock:
            for stream in self._streams.values():
                stream.send(event_type, data)

    @property
    def active_count(self) -> int:
        return sum(1 for s in self._streams.values() if s.is_active)


# Global stream manager
stream_manager = StreamManager()
