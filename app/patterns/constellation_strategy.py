from __future__ import annotations
from abc import ABC, abstractmethod
from app.domain.contracts import ConstellationConfig, OrbitType


class ConstellationStrategy(ABC):
    """
    Strategy Deseni: Seçilen yörünge tipine (LEO / MEO) göre
    varsayılan takımyıldız parametrelerini üretir.
    """

    @abstractmethod
    def build_config(
        self,
        altitude_km: float | None = None,
        inclination_deg: float | None = None,
        num_planes: int | None = None,
        sats_per_plane: int | None = None,
        carrier_freq_ghz: float = 20.0,
        tx_power_dbw: float | None = None,
        rx_antenna_gain_dbi: float | None = None,
    ) -> ConstellationConfig:
        ...


class LeoConstellationStrategy(ConstellationStrategy):
    def build_config(
        self,
        altitude_km: float | None = None,
        inclination_deg: float | None = None,
        num_planes: int | None = None,
        sats_per_plane: int | None = None,
        carrier_freq_ghz: float = 20.0,
        tx_power_dbw: float | None = None,
        rx_antenna_gain_dbi: float | None = None,
    ) -> ConstellationConfig:
        return ConstellationConfig(
            orbit_type=OrbitType.LEO,
            altitude_km=600.0 if altitude_km is None else altitude_km,
            inclination_deg=53.0 if inclination_deg is None else inclination_deg,
            num_planes=6 if num_planes is None else num_planes,
            sats_per_plane=11 if sats_per_plane is None else sats_per_plane,
            carrier_freq_ghz=carrier_freq_ghz,
            tx_power_dbw=15.0 if tx_power_dbw is None else tx_power_dbw,
            rx_antenna_gain_dbi=32.0 if rx_antenna_gain_dbi is None else rx_antenna_gain_dbi,
        )


class MeoConstellationStrategy(ConstellationStrategy):
    def build_config(
        self,
        altitude_km: float | None = None,
        inclination_deg: float | None = None,
        num_planes: int | None = None,
        sats_per_plane: int | None = None,
        carrier_freq_ghz: float = 20.0,
        tx_power_dbw: float | None = None,
        rx_antenna_gain_dbi: float | None = None,
    ) -> ConstellationConfig:
        return ConstellationConfig(
            orbit_type=OrbitType.MEO,
            altitude_km=10000.0 if altitude_km is None else altitude_km,
            inclination_deg=55.0 if inclination_deg is None else inclination_deg,
            num_planes=4 if num_planes is None else num_planes,
            sats_per_plane=8 if sats_per_plane is None else sats_per_plane,
            carrier_freq_ghz=carrier_freq_ghz,
            tx_power_dbw=20.0 if tx_power_dbw is None else tx_power_dbw,
            rx_antenna_gain_dbi=34.0 if rx_antenna_gain_dbi is None else rx_antenna_gain_dbi,
        )


CONSTELLATION_STRATEGY_MAP: dict[OrbitType, ConstellationStrategy] = {
    OrbitType.LEO: LeoConstellationStrategy(),
    OrbitType.MEO: MeoConstellationStrategy(),
}