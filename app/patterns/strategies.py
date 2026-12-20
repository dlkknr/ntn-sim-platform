from __future__ import annotations
from abc import ABC, abstractmethod
import math
import numpy as np
from app.domain.contracts import ChannelModelType, SimulationRequestContract


class ChannelLossStrategy(ABC):
    """
    Strategy Deseni: Seçilen kanal modeline göre ek kayıp/sönümleme (dB) hesaplar.
    """

    @abstractmethod
    def compute_extra_loss_db(
        self,
        request: SimulationRequestContract,
        elevation_deg: float,
        rng: np.random.Generator,
    ) -> float:
        ...


class AwgnChannelStrategy(ChannelLossStrategy):
    def compute_extra_loss_db(
        self,
        request: SimulationRequestContract,
        elevation_deg: float,
        rng: np.random.Generator,
    ) -> float:
        return float(rng.normal(0.0, 0.5))


class ItuRP618ChannelStrategy(ChannelLossStrategy):
    """Yağmur ve atmosferik gaz zayıflaması yaklaşımı."""

    def compute_extra_loss_db(
        self,
        request: SimulationRequestContract,
        elevation_deg: float,
        rng: np.random.Generator,
    ) -> float:
        elev_rad = math.radians(max(elevation_deg, 5.0))
        rain_factor = (request.rain_rate_mm_hr ** 0.72) / math.sin(elev_rad)
        atmospheric_gas_db = 0.35 / math.sin(elev_rad)
        scintillation_db = float(rng.normal(0.0, 0.8))
        return max(0.0, rain_factor * 0.25 + atmospheric_gas_db + scintillation_db)


class ItuRP681ChannelStrategy(ChannelLossStrategy):
    """Mobil/arazi NTN gölgeleme ve çok yolluluk yaklaşımı."""

    def compute_extra_loss_db(
        self,
        request: SimulationRequestContract,
        elevation_deg: float,
        rng: np.random.Generator,
    ) -> float:
        shadowing_sigma = 4.5 if elevation_deg < 25.0 else 1.8
        return float(rng.normal(2.0, shadowing_sigma))


class RicianNtnChannelStrategy(ChannelLossStrategy):
    """3GPP NTN Rician sönümleme yaklaşımı."""

    def compute_extra_loss_db(
        self,
        request: SimulationRequestContract,
        elevation_deg: float,
        rng: np.random.Generator,
    ) -> float:
        k_factor_linear = 10.0 ** (max(elevation_deg, 5.0) / 10.0)
        los_amp = math.sqrt(k_factor_linear / (k_factor_linear + 1.0))
        scat_sigma = math.sqrt(1.0 / (2.0 * (k_factor_linear + 1.0)))
        h_real = los_amp + float(rng.normal(0.0, scat_sigma))
        h_imag = float(rng.normal(0.0, scat_sigma))
        fading_power = max(1e-4, h_real ** 2 + h_imag ** 2)
        return float(-10.0 * math.log10(fading_power))


CHANNEL_STRATEGY_MAP: dict[ChannelModelType, ChannelLossStrategy] = {
    ChannelModelType.AWGN: AwgnChannelStrategy(),
    ChannelModelType.ITU_R_P618: ItuRP618ChannelStrategy(),
    ChannelModelType.ITU_R_P681: ItuRP681ChannelStrategy(),
    ChannelModelType.RICIAN_NTN: RicianNtnChannelStrategy(),
}