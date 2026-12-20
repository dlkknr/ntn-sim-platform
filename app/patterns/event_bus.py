from __future__ import annotations
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List

EventCallback = Callable[[Dict[str, Any]], None]


class SimulationEventBus:
    """
    Observer / Pub-Sub Deseni: İlerleme (progress), el değiştirme (handover)
    ve iş durumu (job_completed / job_failed) olaylarını abonelerine yayınlar.
    """

    def __init__(self) -> None:
        self._subscribers: Dict[str, List[EventCallback]] = defaultdict(list)
        self._history: List[Dict[str, Any]] = []

    def subscribe(self, event_type: str, callback: EventCallback) -> None:
        self._subscribers[event_type].append(callback)

    def publish(self, event_type: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        event = {
            "event_type": event_type,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "payload": payload,
        }
        self._history.append(event)
        for cb in list(self._subscribers.get(event_type, [])):
            cb(event)
        for cb in list(self._subscribers.get("*", [])):
            cb(event)
        return event

    def recent_events(self, limit: int = 100) -> List[Dict[str, Any]]:
        return self._history[-limit:]