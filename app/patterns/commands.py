from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from app.domain.contracts import SimulationRequestContract, SimulationResultContract
from app.patterns.event_bus import SimulationEventBus
from app.ports.repository_port import SimulationRepositoryPort
from app.ports.simulation_port import SimulationEnginePort


class SimulationCommand(ABC):
    """Command Deseni: Çalıştırılabilir simülasyon komutu arayüzü."""

    @abstractmethod
    def execute(self) -> Dict[str, Any]:
        ...


class RunSimulationCommand(SimulationCommand):
    def __init__(
        self,
        job_id: str,
        request: SimulationRequestContract,
        engine: SimulationEnginePort,
        repository: SimulationRepositoryPort,
        event_bus: Optional[SimulationEventBus] = None,
    ) -> None:
        self.job_id = job_id
        self.request = request
        self.engine = engine
        self.repository = repository
        self.event_bus = event_bus

    def execute(self) -> Dict[str, Any]:
        if self.event_bus:
            self.event_bus.publish(
                "job_started",
                {
                    "job_id": self.job_id,
                    "scenario_id": self.request.scenario_id,
                    "scenario_hash": self.request.compute_deterministic_hash(),
                    "engine": self.engine.engine_name,
                },
            )

        def on_progress(pct: int, message: str) -> None:
            if self.event_bus:
                self.event_bus.publish(
                    "progress",
                    {
                        "job_id": self.job_id,
                        "progress_pct": pct,
                        "message": message,
                    },
                )

        result: SimulationResultContract = self.engine.run_simulation(
            self.request, progress_callback=on_progress
        )

        if self.event_bus:
            for ho in result.handover_events:
                self.event_bus.publish(
                    "handover",
                    {
                        "job_id": self.job_id,
                        "time_sec": ho.time_sec,
                        "user_id": ho.user_id,
                        "from_satellite_id": ho.from_satellite_id,
                        "to_satellite_id": ho.to_satellite_id,
                        "reason": ho.reason,
                    },
                )

        run_id = self.repository.save_result(result)

        if self.event_bus:
            self.event_bus.publish(
                "job_completed",
                {
                    "job_id": self.job_id,
                    "run_id": run_id,
                    "scenario_id": self.request.scenario_id,
                    "summary": result.summary.model_dump(),
                },
            )

        return {"run_id": run_id, "result": result}