from __future__ import annotations

import queue
import threading
import uuid
from typing import Any, Dict, Optional

from app.patterns.commands import SimulationCommand
from app.patterns.event_bus import SimulationEventBus


class AsyncSimulationJobQueue:
    """
    Asenkron İş Kuyruğu: Ağır simülasyon komutlarını ayrı işçi iş parçacığında
    (worker thread) çalıştırarak arayüzü ve API'yi bloklamaz.
    """

    def __init__(self, event_bus: Optional[SimulationEventBus] = None) -> None:
        self._queue: queue.Queue[tuple[str, SimulationCommand]] = queue.Queue()
        self._jobs: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()
        self._event_bus = event_bus
        self._stop_event = threading.Event()
        self._worker = threading.Thread(target=self._worker_loop, daemon=True)
        self._worker.start()

    def enqueue(self, command: SimulationCommand, job_id: Optional[str] = None) -> str:
        jid = job_id or f"JOB-{uuid.uuid4().hex[:8].upper()}"
        with self._lock:
            self._jobs[jid] = {
                "job_id": jid,
                "status": "QUEUED",
                "progress_pct": 0,
                "message": "Kuyrukta bekliyor",
                "run_id": None,
                "error": None,
            }
        self._queue.put((jid, command))
        return jid

    def update_progress(self, job_id: str, progress_pct: int, message: str) -> None:
        clamped = max(0, min(100, int(progress_pct)))
        with self._lock:
            if job_id in self._jobs:
                self._jobs[job_id]["status"] = "RUNNING"
                self._jobs[job_id]["progress_pct"] = clamped
                self._jobs[job_id]["message"] = message

    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            job = self._jobs.get(job_id)
            return dict(job) if job else None

    def list_jobs(self) -> list[Dict[str, Any]]:
        with self._lock:
            return [dict(j) for j in self._jobs.values()]

    @staticmethod
    def _extract_run_id(outcome: Any) -> Optional[str]:
        if isinstance(outcome, dict):
            run_id = outcome.get("run_id")
            return str(run_id) if run_id is not None else None
        run_id = getattr(outcome, "run_id", None)
        return str(run_id) if run_id is not None else None

    def _worker_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                jid, cmd = self._queue.get(timeout=0.2)
            except queue.Empty:
                continue

            with self._lock:
                if jid in self._jobs:
                    self._jobs[jid]["status"] = "RUNNING"
                    self._jobs[jid]["message"] = "Çalıştırılıyor..."

            try:
                outcome = cmd.execute()
                run_id = self._extract_run_id(outcome)
                with self._lock:
                    if jid in self._jobs:
                        self._jobs[jid]["status"] = "COMPLETED"
                        self._jobs[jid]["progress_pct"] = 100
                        self._jobs[jid]["message"] = "Tamamlandı"
                        self._jobs[jid]["run_id"] = run_id
            except Exception as exc:
                with self._lock:
                    if jid in self._jobs:
                        self._jobs[jid]["status"] = "FAILED"
                        self._jobs[jid]["message"] = "Hata oluştu"
                        self._jobs[jid]["error"] = str(exc)
                if self._event_bus:
                    self._event_bus.publish(
                        "job_failed", {"job_id": jid, "error": str(exc)}
                    )
            finally:
                self._queue.task_done()

    def shutdown(self, timeout: float = 2.0) -> None:
        self._stop_event.set()
        if self._worker.is_alive():
            self._worker.join(timeout=timeout)