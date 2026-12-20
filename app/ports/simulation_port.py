from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Callable, Optional
from app.domain.contracts import SimulationRequestContract, SimulationResultContract


class SimulationEnginePort(ABC):
    """
    Uygulama katmanının simülasyon motoruyla (Mock veya MATLAB)
    konuştuğu soyut port arayüzü.
    """

    @property
    @abstractmethod
    def engine_name(self) -> str:
        ...

    @property
    @abstractmethod
    def engine_version(self) -> str:
        ...

    @abstractmethod
    def run_simulation(
        self,
        request: SimulationRequestContract,
        progress_callback: Optional[Callable[[int, str], None]] = None,
    ) -> SimulationResultContract:
        ...