from __future__ import annotations
from abc import ABC, abstractmethod
from typing import List, Optional
from app.domain.contracts import SimulationResultContract


class SimulationRepositoryPort(ABC):
    @abstractmethod
    def save_result(self, result: SimulationResultContract) -> str:
        ...

    @abstractmethod
    def get_by_run_id(self, run_id: str) -> Optional[SimulationResultContract]:
        ...

    @abstractmethod
    def list_runs(self) -> List[dict]:
        ...